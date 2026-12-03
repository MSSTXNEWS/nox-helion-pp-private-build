import json, os, sys, tempfile, unittest
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import razum_service as RS
class T(unittest.TestCase):
    def test_hold_without_report(self):
        with mock.patch.dict(os.environ, {"NOX_INTEGRATION_REPORT": "/nonexistent/x.json"}):
            b = RS.brain_status(); self.assertEqual(b["state"], "HOLD"); self.assertIn("nox_bringup", b["advice"])
    def test_active_hold_roles(self):
        p = tempfile.mkdtemp() + "/r.json"
        json.dump({"swap": "up", "body": "up", "roles_closed": {"coder": {}}, "roles_missing": ["reward"], "waiting_for_download": [{"name": "m1"}], "ts": 1}, open(p, "w"))
        with mock.patch.dict(os.environ, {"NOX_INTEGRATION_REPORT": p}):
            b = RS.brain_status()
        self.assertEqual(b["roles"], {"coder": "ACTIVE", "reward": "HOLD"}); self.assertEqual(b["waiting_download"], 1); self.assertEqual(b["state"], "ACTIVE")
if __name__ == "__main__": unittest.main()
