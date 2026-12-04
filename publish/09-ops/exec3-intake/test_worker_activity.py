from pathlib import Path
import unittest
from worker_activity import holds,worker_argv,activity
import tempfile

class LeaseSnapshot(unittest.TestCase):
    def test_only_live_exclusive_flock_entries_can_match(self):
        locks="1: FLOCK ADVISORY WRITE 555 00:2f:123 0 EOF\n2: POSIX ADVISORY WRITE 555 00:2f:1 0 EOF\n"
        self.assertEqual(holds(locks),{(555,0,47,123)})
    def test_exact_selfwork_serve(self):
        root=Path("/workspace/nox")
        self.assertTrue(worker_argv(root,b"python3\x00/workspace/nox/razum/selfwork.py\x00serve\x00"))
        self.assertFalse(worker_argv(root,b"python3\x00/workspace/nox/razum/selfwork.py\x00status\x00"))
    def test_missing_activity_never_implies_no_workers(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertIsNone(activity(Path(d))["total_active_agents"])
