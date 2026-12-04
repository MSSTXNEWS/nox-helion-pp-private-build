import unittest
from pathlib import Path
from unittest.mock import patch

import capacity_inventory as cap

MOUNTS="17 2 0:42 / /test/group rw - cgroup2 cgroup rw"
NOW=1234

def valid():
    return {"ts":NOW, "body":{"port":8104}, "swap":{"port":8100},
            "advisors":{"coder":{"status":"up","via":"direct","kind":"resident",
                                 "port":8193,"url":"http://127.0.0.1:8193","model":"coder-30b"}}}

class Capacity(unittest.TestCase):
    def test_v2_visible_parent(self):
        data = {"team/child/cpu.max":"400000 100000","team/cpu.max":"150000 100000","cpu.max":"max 100000",
                "team/child/memory.max":"4000","team/child/memory.current":"1000",
                "team/memory.max":"3000","team/memory.current":"1800",
                "memory.max":"max","memory.current":"2000"}
        res=cap.resource_limits("0::/team/child",MOUNTS,lambda path,_:data[str(path.relative_to("/test/group"))])
        self.assertEqual(res["cpu"]["minimum"],1.5)
        self.assertEqual(res["memory"]["minimum"],3000)
        self.assertEqual(res["memory"]["headroom_bytes"],1200)
    def test_v1_mount_with_root_prefix(self):
        mounts=("10 2 0:30 /team /visible/cpu rw - cgroup cgroup rw,cpu,cpuacct\n"
                "11 2 0:31 /team /visible/mem rw - cgroup cgroup rw,memory")
        self.assertEqual(cap.cgroup_dirs("3:cpu,cpuacct:/team/leaf\n4:memory:/team/leaf",mounts,"cpu"),
                         (1,[Path("/visible/cpu/leaf"),Path("/visible/cpu")]))
        self.assertEqual(cap.cgroup_dirs("0::/../../outside",MOUNTS,"cpu"),(None,[]))
    def test_unknown_not_unlimited(self):
        def absent(*args):
            raise FileNotFoundError
        self.assertEqual(cap.resource_limits("0::/team",MOUNTS,absent)["cpu"]["status"],"unknown")
    def test_meminfo_and_gpu_units(self):
        self.assertEqual(cap.meminfo("MemTotal:  12 kB\nMemAvailable: 4 kB\nSecret: 1 kB"),
                         {"MemTotal":12288,"MemAvailable":4096})
        self.assertEqual(cap.parse_gpu("0, Quadro RTX 8000, 49152, 200"),[{"index":0,"model":"Quadro RTX 8000","total_mib":49152,"free_mib":200}])
        with self.assertRaises(ValueError):
            cap.parse_gpu("0, Quadro RTX 8000, 20, 200")

class Coder(unittest.TestCase):
    def test_positive_metadata_only(self):
        calls=[]
        def get(port,path):
            calls.append((port,path))
            return {"status":"ok"} if path=="/health" else {"data":[{"id":"coder-30b"}]}
        out=cap.probe(valid(),8193,"coder-30b",now=NOW,get=get)
        self.assertEqual(calls,[(8193,"/health"),(8193,"/v1/models")])
        self.assertEqual(out["status"],"READY_METADATA_ONLY")
        self.assertIs(out["inference_run"],False)
    def test_stale_swap_wrong_url_and_port_never_contact(self):
        def get(*args):
            raise AssertionError("invalid inventory should not open a probe")
        for changed in ("stale","swap","wrong_host","body","alias"):
            t=valid()
            if changed=="stale": t["ts"]-=301
            elif changed=="swap": t["advisors"]["coder"]["via"]="swap"
            elif changed=="wrong_host": t["advisors"]["coder"]["url"]="http://localhost:8193"
            elif changed=="body": t["body"]["port"]=8193
            else: t["advisors"]["coder"]["model"]="different"
            self.assertEqual(cap.probe(t,8193,"coder-30b",now=NOW,get=get)["status"],"HOLD")
    def test_single_live_alias_and_ok_health_required(self):
        self.assertEqual(cap.probe(valid(),8193,"coder-30b",now=NOW,get=lambda *_:{"status":"loading"})["reason"],
                         "health_not_ready")
        def get(port,path):
            return {"status":"ok"} if path=="/health" else {"data":[{"id":"coder-30b"},{"id":"other"}]}
        self.assertEqual(cap.probe(valid(),8193,"coder-30b",now=NOW,get=get)["reason"],
                         "exact_single_live_alias_not_verified")
    def test_http_transport_never_redirects_or_uses_authorization(self):
        with patch.object(cap.http.client,"HTTPConnection") as constructor:
            conn=constructor.return_value
            conn.getresponse.return_value.status=307
            with self.assertRaises(ValueError):
                cap.local_get(8193,"/health")
            constructor.assert_called_once_with("127.0.0.1",8193,timeout=2)
            conn.request.assert_called_once_with("GET","/health",headers={"Accept":"application/json","Connection":"close"})
            conn.close.assert_called_once()
            with self.assertRaises(ValueError):
                cap.local_get(8193,"/v1/chat/completions")
if __name__=="__main__":
    unittest.main()
