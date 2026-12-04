from pathlib import Path
import tempfile
import unittest

import receipt_pair_install as install


class ReceiptPairTest(unittest.TestCase):
    def test_paired_replacement_and_verified_rollback(self):
        old = (b"old poller", b"old router")
        new = (b"new poller", b"new router")
        r = install.run_fixture(old, new)
        self.assertEqual(r, {"fixture_installed": True, "rollback_verified": True,
                             "files": 3, "live_applied": False})

    def test_failure_after_first_write_restores_both_copies_and_router(self):
        r = install.run_fixture((b"old p", b"old r"), (b"new p", b"new r"), fail_after=1)
        self.assertFalse(r["fixture_installed"])
        self.assertTrue(r["rollback_verified"])
        self.assertEqual(r["files"], 3)

    def test_exact_known_launchers_and_unrecognized_paths(self):
        for poller in install.POLLERS:
            self.assertEqual(install.poller_target([
                "/bin/bash", "-lc",
                f"while true; do timeout -k 20 5400 /workspace/nox/venv/bin/python -I /{poller}; sleep 30; done"
            ]), poller)
        self.assertEqual(install.router_target(["/usr/bin/python3", "-I", "/" + install.ROUTER, "--run"]),
                         install.ROUTER)
        with self.assertRaises(ValueError):
            install.router_target(["/usr/bin/python3", "-I", "/tmp/file.py", "--run"])
        with self.assertRaises(ValueError):
            install.poller_target(["/bin/bash", "-lc", "unrecognized command"])

    def test_symlink_and_wrong_source_hash_refused(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / install.FILES[0]).write_bytes(b"not pinned")
            (root / install.FILES[1]).symlink_to(root / install.FILES[0])
            with self.assertRaises(OSError):
                install.pinned(root, install.NEW)
            (root / install.FILES[1]).unlink()
            (root / install.FILES[1]).write_bytes(b"not pinned either")
            with self.assertRaises(ValueError):
                install.pinned(root, install.NEW)


if __name__ == "__main__":
    unittest.main()
