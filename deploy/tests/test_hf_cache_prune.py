import csv
import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location(
    "hf_cache_prune", Path(__file__).resolve().parents[1] / "hf_cache_prune.py")
cache = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cache)


class CachePruneTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        base = Path(self.temp.name)
        self.shm = base / "shm"
        self.root = self.shm / "cache"
        self.models = self.shm / "models"
        self.hub = self.root / "hub"
        self.audit = base / "state" / "prune.tsv"
        self.hub.mkdir(parents=True)
        self.models.mkdir()
        self.file = self.hub / "cached"
        self.file.write_bytes(b"fixture")

    def prune(self, **kw):
        opts = dict(shm=self.shm, quiesced=True, scan=set)
        opts.update(kw)
        return cache.prune(self.root, self.audit, self.models, **opts)

    def test_only_regular_allowlisted_unaliased_files(self):
        path = self.models / "weight"
        path.write_text("model")
        (self.hub / "symlink").symlink_to(path)
        os.link(path, self.hub / "hardlink")
        os.mkfifo(self.hub / "pipe")
        (self.root / "outside").write_text("outside")
        self.assertEqual(self.prune(), (1, 7))
        self.assertFalse(self.file.exists())
        for p in (self.hub / "symlink", self.hub / "hardlink", self.hub / "pipe",
                  self.root / "outside", path):
            self.assertTrue(p.exists())
        with self.audit.open(newline="") as stream:
            rows = list(csv.DictReader(stream, delimiter="\t"))
        self.assertEqual([x["event"] for x in rows], ["begin", "intent", "deleted"])
        self.assertEqual(rows[-1]["path"], str(self.file))
        self.assertEqual(rows[-1]["bytes"], "7")

    def test_requires_quiescence(self):
        with self.assertRaisesRegex(ValueError, "pause all HF cache users"):
            self.prune(quiesced=False)
        self.assertTrue(self.file.exists())
        self.assertFalse(self.audit.exists())

    def test_rejects_model_overlap_and_root_alias(self):
        with self.assertRaisesRegex(ValueError, "overlaps"):
            cache.prune(self.root, self.audit, self.hub, quiesced=True, shm=self.shm, scan=set)
        alias = self.shm / "alias"
        alias.symlink_to(self.root, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "real child"):
            cache.prune(alias, self.audit, self.models, quiesced=True, shm=self.shm, scan=set)
        self.assertTrue(self.file.exists())

    def test_audit_symlink_and_write_failure_never_unlink(self):
        self.audit.parent.mkdir()
        hidden = self.audit.parent / "other"
        hidden.write_text("untouched")
        self.audit.symlink_to(hidden)
        with self.assertRaises(OSError):
            self.prune()
        self.assertTrue(self.file.exists())
        self.assertEqual(hidden.read_text(), "untouched")
        self.audit.unlink()
        with patch.object(cache.os, "fsync", side_effect=[None, None, OSError("disk full")]):
            with self.assertRaisesRegex(OSError, "disk full"):
                self.prune()
        self.assertTrue(self.file.exists())

    def test_busy_before_or_after_durable_intent_is_kept(self):
        key = (self.file.stat().st_dev, self.file.stat().st_ino)
        self.assertEqual(self.prune(scan=lambda: {key}), (0, 0))
        with patch.object(cache, "busy_inodes") as unused:  # explicit injection
            calls = iter((set(), {key}))
            self.assertEqual(self.prune(scan=lambda: next(calls)), (0, 0))
            unused.assert_not_called()
        self.assertTrue(self.file.exists())

    def test_path_replaced_after_scan_is_kept(self):
        calls = 0

        def scan():
            nonlocal calls
            calls += 1
            if calls == 2:
                self.file.rename(self.hub / "original")
                self.file.write_bytes(b"new")
            return set()

        self.assertEqual(self.prune(scan=scan), (0, 0))
        self.assertEqual(self.file.read_bytes(), b"new")
        self.assertEqual((self.hub / "original").read_bytes(), b"fixture")

    def test_process_scan_failure_is_fail_closed(self):
        def scan():
            raise PermissionError("not allowed to inspect /proc")
        with self.assertRaises(PermissionError):
            self.prune(scan=scan)
        self.assertTrue(self.file.exists())

    def test_fd_and_mmap_inode_read(self):
        proc = Path(self.temp.name) / "proc"
        task = proc / "123"
        (task / "fd").mkdir(parents=True)
        (task / "fd" / "7").symlink_to(self.file)
        d = self.models.stat().st_dev
        (task / "maps").write_text(
            f"0-1 r-xp 0 {os.major(d):x}:{os.minor(d):x} 1234 /renamed\n")
        s = self.file.stat()
        self.assertEqual(cache.busy_inodes(proc), {(s.st_dev, s.st_ino), (d, 1234)})


if __name__ == "__main__":
    unittest.main()
