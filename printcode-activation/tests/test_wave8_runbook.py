"""WAVE-8b: исполнимость RUNBOOK_LAUNCH: живой слой веба монтируется в совет (HOLD без назначения), swarm_check проверяет оригинальные TaskID."""
import json, subprocess, sys, unittest
from pathlib import Path
from _env import make_env
from nox.orch import wiring
from nox.passport import index

ROOT = Path(__file__).resolve().parent.parent


class Live(unittest.TestCase):
    def test_live_without_consilium_is_hold_but_live_present(self):
        make_env(); r = wiring.build_live_chat({"backend": {"base_url": "http://127.0.0.1:1/v1", "model_map": {}}})
        self.assertIsNone(r["chat"]); self.assertEqual(r["why"], "HOLD_CONSILIUM_NOT_DESIGNATED"); self.assertIsNotNone(r["live"])
    def test_example_config_has_consilium_placeholders(self):
        c = json.loads((ROOT / "config/nox_config.example.json").read_text()); self.assertEqual(c["consilium"]["advisors"], ["r1", "r2", "srch", "r4"]); self.assertIn("предложено координатором", c["consilium"]["_proposed"])


class Swarm(unittest.TestCase):
    def run_(self, d, expect=1):
        p = subprocess.run([sys.executable, "-I", str(ROOT / "tools/swarm_check.py"), "--state", str(d), "--expect", str(expect)], capture_output=True, text=True, cwd=ROOT); return p.returncode, json.loads(p.stdout)
    def test_original_ids_and_mismatch(self):
        d, _ = make_env(); from nox.orch.taskadmin import TaskAdmin; recs = index.load(); tid = next(iter(recs)); rev = recs[tid]["row_sha"]
        a = TaskAdmin(); a.add(tid, rev); a.claim(tid, rev, "w01")
        rc, o = self.run_(d, 1); self.assertEqual((rc, o["verdict"], o["active_workers"]), (0, "SWARM_OK", 1))
        rc, o = self.run_(d, 3); self.assertEqual(rc, 1); self.assertIn("активных воркеров 1 < 3", o["why"])
        a.add("FAKE-ID", "x" * 8); a.claim("FAKE-ID", "x" * 8, "w02"); rc, o = self.run_(d, 1); self.assertEqual(rc, 1); self.assertTrue(o["why"][0].startswith("ORIGINAL_MISMATCH"))
if __name__ == "__main__": unittest.main()


class Runner(unittest.TestCase):
    def test_update_run_honest_hold_without_config(self):
        d, _ = make_env(); p = subprocess.run([sys.executable, "-I", str(ROOT / "tools/update_run.py"), "--state", str(d), "stop"], capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(p.returncode, 1); self.assertEqual(json.loads(p.stdout)["status"], "HOLD")
