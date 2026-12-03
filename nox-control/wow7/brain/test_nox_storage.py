import concurrent.futures
import contextlib
import hashlib
import io
import json
import multiprocessing
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest import mock
import urllib.request

import nox_storage as st


DATA = b"fixture-v1"


class Storage(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.shm = tempfile.TemporaryDirectory(dir="/dev/shm")
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.shm.cleanup)
        self.root = Path(self.tmp.name)
        self.ram = Path(self.shm.name) / "owned"
        self.cfg = self.root / "config/nox_storage_manifest.json"
        self.cfg.parent.mkdir()
        self.item={"id":"weight","kind":"weights","bytes":len(DATA),"sha256":hashlib.sha256(DATA).hexdigest(),
                   "license":"Apache-2.0","ref":"test-commit","url":"https://huggingface.co/acme/test/resolve/test-commit/test.bin"}
        self.write(self.item)
        self.env=mock.patch.dict(os.environ,{"NOX_RAM_LIMIT_BYTES":str(128*st.MIB)})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.fetches=0

    def write(self,*items,**extra):
        self.cfg.write_text(json.dumps({"items":items,**extra}))

    def transport(self,url,timeout):
        self.fetches+=1
        return io.BytesIO(DATA)

    def get(self, **kwargs):
        return st.ensure_in_ram(self.root,"weight",ram_root=self.ram,transport=kwargs.pop("transport",self.transport),**kwargs)

    def inventory(self, **kwargs):
        return st.disk_inventory(self.root,ram_root=self.ram,**kwargs)

    def test_missing_and_read_only_inventory(self):
        self.cfg.unlink()
        self.assertEqual(self.inventory()["status"],"manifest_missing")
        self.assertFalse(self.ram.exists())
        self.write(self.item, {"id":"notes","kind":"unique","local_path":"secret.txt"})
        r=self.inventory()
        self.assertEqual(r["protected"],["notes"])
        self.assertEqual(r["keep"],["notes"])
        self.assertEqual(r["remote"],["weight"])
        self.assertEqual(r["ram_only"],["weight"])
        self.assertFalse(self.ram.exists())

    def test_hot_and_repair(self):
        p=self.get()
        self.assertEqual(p.read_bytes(),DATA)
        self.assertEqual(self.get(),p)
        self.assertEqual(self.fetches,1)
        p.write_bytes(b"wrong!!!!")
        self.assertEqual(self.get().read_bytes(),DATA)
        self.assertEqual(self.fetches,2)

    def test_sha_size_and_unexpected_redirect_rejected(self):
        class Stream(io.BytesIO):
            def geturl(self): return "https://arbitrary.example/file"
        for obj,reason in ((io.BytesIO(b"x"),"size_mismatch"),(io.BytesIO(DATA+b"x"),"size_mismatch"),
                           (io.BytesIO(b"x"*len(DATA)),"sha256_mismatch"),(Stream(DATA),"publisher_not_allowed")):
            with self.subTest(reason=reason), self.assertRaisesRegex(st.StorageError,reason):
                self.get(transport=lambda u,t:obj)
            self.assertFalse(any(self.ram.glob("*.blob")))
            self.assertFalse(any(self.ram.glob("*.partial")))
            self.assertFalse(any(self.ram.glob("*.reserve")))
        req=urllib.request.Request(self.item["url"])
        with self.assertRaisesRegex(st.StorageError,"publisher_not_allowed"):
            st._Redirect().redirect_request(req,None,302,"redirect",{},"https://evil.example/p")
        for attack in ("http://huggingface.co/a","https://huggingface.co.evil.example/a","https://user@huggingface.co/a","https://huggingface.co:444/a"):
            self.write(dict(self.item,url=attack))
            self.assertEqual(self.inventory()["status"],"manifest_invalid")

    def test_offline_corruption_and_durable_separation(self):
        local=self.root/"pinned.bin"
        self.write(dict(self.item,offline_required=True,local_path=local.name))
        with self.assertRaisesRegex(st.StorageError,"offline_copy_missing"):
            self.get()
        local.write_bytes(DATA)
        p=self.get()
        self.assertNotEqual(p,local)
        self.assertEqual(self.fetches,0)
        self.assertEqual(self.inventory(verify_local=True)["items"][0]["status"],"local_verified")
        local.write_bytes(bytes(len(DATA)))
        with self.assertRaisesRegex(st.StorageError,"offline_copy_digest_mismatch"): self.get()
        with self.assertRaisesRegex(st.StorageError,"protected_content"): st.release_ram(self.root,"weight",ram_root=self.ram)

    def test_cleanup_and_shared_lease(self):
        p=self.get()
        unchanged=self.root/"keep.txt"
        unchanged.write_text("untouched")
        with st.use_in_ram(self.root,"weight",ram_root=self.ram,transport=self.transport):
            with self.assertRaisesRegex(st.StorageError,"ram_lock_timeout"):
                st.release_ram(self.root,"weight",ram_root=self.ram,timeout=.01)
        self.assertTrue(st.release_ram(self.root,"weight",ram_root=self.ram))
        self.assertFalse(p.exists())
        self.assertEqual(unchanged.read_text(),"untouched")

    def test_concurrent_processes_download_once(self):
        ctx=multiprocessing.get_context("fork")
        counter=ctx.Value("i",0)
        def worker(_):
            def slow(url,timeout):
                with counter.get_lock(): counter.value+=1
                time.sleep(.12)
                return io.BytesIO(DATA)
            self.get(transport=slow)
        procs=[ctx.Process(target=worker,args=(i,)) for i in range(4)]
        for proc in procs: proc.start()
        for proc in procs:
            proc.join(3)
            self.assertEqual(proc.exitcode,0)
        self.assertEqual(counter.value,1)
        self.assertEqual(len(list(self.ram.glob("*.blob"))),1)

    def test_different_concurrent_downloads_reserve_pending_bytes(self):
        import threading
        start,release=threading.Event(),threading.Event()
        other=dict(self.item,id="other",sha256=hashlib.sha256(DATA+b"2").hexdigest(),bytes=len(DATA)+1)
        self.write(self.item,other)
        def slow(url,timeout):
            start.set()
            self.assertTrue(release.wait(2))
            return io.BytesIO(DATA)
        with mock.patch.object(st,"_capacity",return_value=32*st.MIB+len(DATA)+1),concurrent.futures.ThreadPoolExecutor() as pool:
            result=pool.submit(self.get,transport=slow)
            try:
                self.assertTrue(start.wait(2))
                with self.assertRaisesRegex(st.StorageError,"headroom"):
                    st.ensure_in_ram(self.root,"other",ram_root=self.ram,transport=self.transport)
            finally:
                release.set()
            self.assertEqual(result.result().read_bytes(),DATA)

    def test_cap_and_stale_reservation_recovery(self):
        st._store(self.ram)
        fake="a"*64
        (self.ram/(fake+".reserve")).write_text(str(2**45))
        (self.ram/(fake+".partial")).write_bytes(b"incomplete")
        with mock.patch.object(st,"_capacity",return_value=4):
            with self.assertRaisesRegex(st.StorageError,"headroom"):self.get()
        self.assertFalse((self.ram/(fake+".partial")).exists())
        self.assertFalse((self.ram/(fake+".reserve")).exists())
        self.assertEqual(self.fetches,0)
        self.assertEqual(self.get().read_bytes(),DATA)

    def test_private_tmpfs_and_path_policy(self):
        (self.root/"link").symlink_to(self.root.parent)
        self.write(dict(self.item,local_path="link/abc"))
        with self.assertRaisesRegex(st.StorageError,"symlink_local"):self.get()
        self.write(self.item)
        self.ram = self.ram.parent / "existing-private-data"
        self.ram.mkdir(mode=0o700)
        (self.ram/"personal").write_text("saved")
        with self.assertRaisesRegex(st.StorageError,"unowned_tmpfs_directory"):self.get()
        self.assertEqual((self.ram/"personal").read_text(),"saved")
        with mock.patch.object(st,"_fs_type",return_value="ext4"), self.assertRaisesRegex(st.StorageError,"private_tmpfs"):
            st.ensure_in_ram(self.root,"weight",ram_root=self.root/"disk",transport=self.transport)
        self.write(dict(self.item,local_path="../parent"))
        self.assertEqual(self.inventory()["status"],"manifest_invalid")

    def test_callers_pin_digest_before_io_and_hot_readers_share(self):
        with self.assertRaisesRegex(st.StorageError,"manifest_digest_mismatch"):
            self.get(expected_sha256="0"*64)
        self.assertFalse(self.ram.exists())
        self.assertEqual(self.fetches,0)
        options=dict(ram_root=self.ram, transport=self.transport, timeout=0.3,
                     expected_sha256=self.item["sha256"])
        with st.use_in_ram(self.root,"weight",**options) as first:
            with st.use_in_ram(self.root,"weight",**options) as second:
                self.assertEqual(first,second)
        self.assertEqual(self.fetches,1)

    def test_content_alias_protects_same_bytes(self):
        self.write(self.item,dict(self.item,id="also-pinned",local_path="pinned.bin",offline_required=True))
        self.get()
        with self.assertRaisesRegex(st.StorageError,"protected_content"):
            st.release_ram(self.root,"weight",ram_root=self.ram)

    def test_disk_retention_rank_and_hysteresis(self):
        lo=dict(self.item,id="low",bytes=10,sha256=hashlib.sha256(b"l"*10).hexdigest(),reuse_per_week=1,saved_reload_ms=100)
        hi=dict(self.item,id="hi",bytes=10,sha256=hashlib.sha256(b"h"*10).hexdigest(),reuse_per_week=10,saved_reload_ms=100,local_path="hi.bin")
        (self.root/"hi.bin").write_bytes(b"h"*10)
        self.write(lo,hi,warm_cache_budget_bytes=10)
        fs=type("FS",(),{"f_bavail":18_000_000_000,"f_frsize":1})()
        with mock.patch.object(st.os,"statvfs",return_value=fs):
            r=self.inventory(verify_local=True)
            self.assertEqual([i["disk_policy"] for i in r["items"]],["remote_ram","verified_warm"])
            self.assertEqual(r["disk"]["warm_selected_bytes"],10)
            fs.f_bavail=13_000_000_000
            self.assertEqual(self.inventory(previous_pressure="hold")["disk"]["pressure"],"hold")
            self.assertEqual(self.inventory()["disk"]["pressure"],"restrained")
            fs.f_bavail=7_000_000_000
            self.assertEqual(self.inventory()["disk"]["pressure"],"critical")

    def test_parent_cgroup_headroom_and_unreadable_limit(self):
        values={"/proc/self/cgroup":"0::/group/leaf","/proc/self/mountinfo":
                "29 20 0:18 / /cgroups rw - cgroup2 cgroup rw",
                "/cgroups/group/leaf/memory.max":"200","/cgroups/group/leaf/memory.current":"100",
                "/cgroups/group/memory.max":"300","/cgroups/group/memory.current":"270",
                "/cgroups/memory.max":"max"}
        def read(path):
            if str(path) not in values: raise FileNotFoundError()
            return values[str(path)]
        with mock.patch.object(Path,"read_text",read):
            self.assertEqual(st._cgroup_available(),30)
            del values["/cgroups/group/memory.current"]
            self.assertIsNone(st._cgroup_available())

    def test_killed_writer_is_recoverable(self):
        class Crash(io.BytesIO):
            def read(self,size): os._exit(42)
        def worker():
            self.get(transport=lambda url,timeout:Crash(DATA))
        child=multiprocessing.get_context("fork").Process(target=worker)
        child.start()
        child.join(3)
        self.assertEqual(child.exitcode,42)
        self.assertTrue(any(self.ram.glob("*.reserve")))
        self.assertFalse(any(self.ram.glob("*.blob")))
        self.assertEqual(self.get().read_bytes(),DATA)
        self.assertFalse(any(self.ram.glob("*.partial")))
        self.assertFalse(any(self.ram.glob("*.reserve")))

    def test_cgroup_visibility_and_unknown_id(self):
        with mock.patch.dict(os.environ,clear=True),mock.patch.object(st,"_cgroup_available",return_value=None):
            with self.assertRaisesRegex(st.StorageError,"cgroup_capacity_unknown"):self.get()
        with self.assertRaisesRegex(st.StorageError,"unknown_artifact"):
            st.ensure_in_ram(self.root,"https://huggingface.co/a",ram_root=self.ram,transport=self.transport)
        self.assertEqual(self.fetches,0)


if __name__=="__main__":
    unittest.main()
