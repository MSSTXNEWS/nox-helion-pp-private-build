import json, os, sys, tempfile, unittest, stat
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
tmp = tempfile.mkdtemp(); os.environ["NOX_ROOT"] = tmp
stub = os.path.join(tmp, "supctl"); os.environ["NOX_SUPERVISORCTL"] = stub; os.environ["NOX_UNHOLD_SETTLE"] = "0"
os.environ["NOX_ADVISOR_URL"] = "http://127.0.0.1:1"
import nox_unhold as U

def mk():
    os.makedirs(os.path.join(tmp, "channel"), exist_ok=True); os.makedirs(os.path.join(tmp, "state", "task_admin"), exist_ok=True)
    open(stub, "w").write("#!/bin/sh\nif [ \"$1\" = status ] && [ -z \"$2\" ]; then echo 'nox_a FATAL x'; echo 'nox_drive_channel FATAL x'; echo 'nox_ok RUNNING pid 1'; fi\nif [ \"$1\" = status ] && [ -n \"$2\" ]; then echo \"$2 RUNNING pid 5\"; fi\nexit 0\n")
    os.chmod(stub, 0o755)
    json.dump([{"id": "t1", "status": "needs_contract", "title": "x"}, {"id": "t2", "status": "done"}], open(os.path.join(tmp, "state", "task_admin", "registry.json"), "w"))

class T(unittest.TestCase):
    def setUp(self): mk(); [os.remove(p) for p in (U.P("MODE"), U.P("ledger.json"), U.P("receipts.jsonl")) if os.path.exists(p)]
    def test_stop_changes_nothing(self):
        open(os.path.join(tmp, "channel", "STOP"), "w").close()
        open(U.P("MODE"), "w").write("apply") if os.path.isdir(U.ST) else (os.makedirs(U.ST), open(U.P("MODE"), "w").write("apply"))
        self.assertEqual(U.cycle(), "STOP"); self.assertFalse(os.path.exists(U.P("ledger.json"))); self.assertFalse(os.path.exists(U.P("receipts.jsonl")))
        os.remove(os.path.join(tmp, "channel", "STOP"))
    def test_diagnose_no_fix(self):
        os.makedirs(U.ST, exist_ok=True); st = U.cycle()
        self.assertEqual(st["mode"], "diagnose"); self.assertEqual(st["stats"]["fixed"], 0); self.assertFalse(os.path.exists(U.P("receipts.jsonl")))
        led = json.load(open(U.P("ledger.json"))); self.assertEqual(led["SUP:nox_a"]["cls"], "AUTO"); self.assertEqual(led["SUP:nox_drive_channel"]["cls"], "OWNER")
        self.assertEqual(led["TASK:t1"]["cls"], "ADVISOR"); self.assertIn("BLK-K1-02", open(U.P("OWNER_QUEUE.md")).read())
    def test_apply_restart_with_receipt_not_protected(self):
        os.makedirs(U.ST, exist_ok=True); open(U.P("MODE"), "w").write("apply")
        U.reserves = lambda: {"ok": True}
        st = U.cycle(); self.assertEqual(st["stats"]["fixed"], 1)
        r = [json.loads(l) for l in open(U.P("receipts.jsonl"))]; self.assertEqual([x["id"] for x in r], ["SUP:nox_a"]); self.assertTrue(r[0]["verified"])
    def test_apply_blocked_by_reserve(self):
        os.makedirs(U.ST, exist_ok=True); open(U.P("MODE"), "w").write("apply"); U.reserves = lambda: {"ok": False}
        self.assertEqual(U.cycle()["stats"]["fixed"], 0)
    def test_protected_runbook_refuses(self):
        self.assertFalse(U.rb_supervisor_restart("caddy")[0]); self.assertFalse(U.rb_supervisor_restart("nox_drive_channel")[0])
    def test_empty_flock_not_stale(self):
        p = os.path.join(tmp, "state", "y.json.lock"); open(p, "w").close(); os.utime(p, (1, 1)); self.assertNotIn(p, U.stale_locks())
    def test_stale_lock_live_pid_kept(self):
        p = os.path.join(tmp, "state", "x.lock"); open(p, "w").write(str(os.getpid())); self.assertFalse(U.rb_stale_lock(p)[0]); self.assertTrue(os.path.exists(p))
if __name__ == "__main__": unittest.main()
