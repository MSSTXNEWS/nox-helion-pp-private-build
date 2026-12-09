"""WAVE-5: сквозной проход цикла (паспорт -> очередь -> захват -> vibecode -> проверка -> предложение) на фейковом бэкенде; TL1, не нативно."""
import json, tempfile, unittest
from pathlib import Path
from _env import make_env, make_services


def _metrics():
    from nox.orch.resource_gate import Metrics, GIB
    return Metrics(64 * GIB, 32 * GIB, 500 * GIB, 60, 900, False)


class EndToEnd(unittest.TestCase):
    def _setup(self, ids=("MECH-CAN-RULE-410", "MECH-CAN-RULE-206"), tester=None):
        d, key = make_env(); (d / "STEP_CAP").write_text("3")
        from nox.orch.taskadmin import TaskAdmin; from nox.orch.loop import NoxLoop; from nox.passport import index, queue as pq
        svc, fb = make_services(); admin = TaskAdmin(); svc.admin = admin; recs = index.load()
        for i in ids:
            self.assertEqual(recs[i]["disposition"], "BUILD"); admin.add(i, recs[i]["row_sha"], 1.0, 1.0)
        root = Path(tempfile.mkdtemp())
        return NoxLoop(svc, admin, _metrics, card_fn=pq.make_card_fn(), repo_root=root, tester=tester), admin, fb, d, root

    def test_without_native_tests_stays_open_with_proposal_file(self):
        """Нет прогона тестов (sandbox закрыт refonly) -> TL0, задача возвращается в очередь с cooldown, предложение лежит файлом; ни PROPOSED, ни DONE."""
        loop, admin, fb, d, root = self._setup()
        r = loop.run_turn()
        self.assertEqual(r.status, "HOLD"); self.assertEqual(r.verdict, "HOLD_NATIVE_EVIDENCE"); self.assertEqual(r.tl, 0)
        c = admin.counts(); self.assertFalse(c.get("PROPOSED")); self.assertFalse(c.get("DONE")); self.assertEqual(c.get("OPEN"), 2)
        props = list((d / "proposals").glob("vibe_*.json")); self.assertEqual(len(props), 1); p = json.loads(props[0].read_text())
        self.assertFalse(p["applied"]); self.assertEqual(p["apply_requires"], "OWNER_APPROVAL+TL4+patch_gate"); self.assertTrue(p["target"].startswith("nox/spec/"))
        self.assertIsNone(p["tests_ran_natively"]); self.assertEqual(p["gates"], "HOLD_UNKNOWN"); self.assertEqual(p["test_spec"], "SPEC_WEAK"); self.assertIn("NO_NEGATIVE_CASE", p["spec_advisories"])
        self.assertFalse((root / p["target"]).exists()); self.assertIn("forge", fb.calls); self.assertIn("builder-b", fb.calls)
        r2 = loop.run_turn(); self.assertNotEqual(r2.task_id, r.task_id)                               # cooldown: не крутимся на том же ID
        from nox.safety import journal; self.assertTrue(journal.verify_chain())
        self.assertTrue(any(json.loads(l)["kind"] == "VIBECODE" for l in (d / "journal.jsonl").read_text().splitlines()))
    def test_fake_tester_reaches_proposed_but_never_done(self):
        """Фейковый tester=True (НЕ нативный) -> TL3 -> PROPOSED, канарейка только заявка; DONE невозможен без native_receipt."""
        loop, admin, fb, d, root = self._setup(tester=lambda payload: True)
        r = loop.run_turn()
        self.assertEqual((r.status, r.verdict, r.tl), ("HOLD", "HOLD_NATIVE_EVIDENCE", 3)); c = admin.counts(); self.assertEqual(c.get("PROPOSED"), 1); self.assertFalse(c.get("DONE"))
        self.assertTrue(r.detail["proposal"]); p = json.loads(Path(r.detail["proposal"]).read_text()); self.assertFalse(p["applied"])
        self.assertEqual(r.detail["integration"]["main_allowed"], False)                                   # main — только TL>=4 и владелец
        self.assertIn("canary", json.dumps(r.detail).lower()) if r.detail["canary"] else None
    def test_two_turns_distinct_tasks_then_idle(self):
        loop, admin, fb, d, root = self._setup(tester=lambda p: True)
        loop.run_turn(); loop.run_turn(); props = [json.loads(p.read_text())["task_id"] for p in (d / "proposals").glob("vibe_*.json")]
        self.assertEqual(sorted(props), ["MECH-CAN-RULE-206", "MECH-CAN-RULE-410"]); self.assertEqual(admin.counts().get("PROPOSED"), 2)
        self.assertEqual(loop.run_turn().status, "IDLE"); self.assertEqual(admin.counts().get("DONE", 0), 0)
    def test_stop_between_turns_halts_cycle(self):
        loop, admin, fb, d, root = self._setup(tester=lambda p: True); loop.run_turn(); n = len(list((d / "proposals").glob("vibe_*.json")))
        (d / "STOP").write_text("x"); r = loop.run_turn(); self.assertEqual(r.status, "STOPPED")
        self.assertEqual(len(list((d / "proposals").glob("vibe_*.json"))), n); self.assertEqual(admin.counts().get("OPEN"), 1)
    def test_forged_protected_target_refused_end_to_end(self):
        make_env(); from nox.orch.vibecode import vibecode; from nox.common import Hold
        svc, fb = make_services(); root = Path(tempfile.mkdtemp())
        for t in ("nox/safety/stop.py", "../x.py", "/etc/x.py", "docs/x.py"):
            with self.assertRaises(Hold): vibecode({"task_id": "T-1", "spec": "x", "acceptance": [], "target_path": t}, svc, root)
        self.assertEqual(fb.calls, [])                                                                           # модели не вызывались
    def test_weak_tests_block_and_gates_pass_do_not_make_pass(self):
        make_env(); from nox.orch.vibecode import vibecode; import _env
        svc, fb = make_services()
        orig = fb.generate
        fb.generate = lambda model, prompt, **kw: "```python\nimport unittest\nclass T(unittest.TestCase):\n    def test_a(self):\n        pass\n```" if model == "builder-b" else orig(model, prompt, **kw)
        root = Path(tempfile.mkdtemp()); card = {"task_id": "T-W", "spec": "сложение", "acceptance": ["a"], "target_path": "nox/spec/x/t_w.py"}
        r = vibecode(card, svc, root, tester=lambda p: True)
        self.assertTrue(any(f.startswith("TEST_SPEC:") for f in r["findings"])); self.assertIsNone(r["tests_ran_natively"]); self.assertNotEqual(r["verdict"], "PASS")   # пустой тест = тест не запускался как доказательство
        svc2, fb2 = make_services(); gr = lambda argv, files: (0, "[]" if "ruff" in argv[0] else json.dumps({"generalDiagnostics": []}), "")
        r2 = vibecode(card, svc2, root, tester=lambda p: None, gate_runner=gr)
        self.assertEqual(r2["gates"], "PASS"); self.assertNotEqual(r2["verdict"], "PASS")                      # гейты != нативный прогон: PASS не появляется
    def test_failed_gates_become_finding(self):
        make_env(); from nox.orch.vibecode import vibecode
        svc, fb = make_services(); gr = lambda argv, files: (1, json.dumps([{"code": "F401", "filename": "a.py", "location": {"row": 1}}]) if "ruff" in argv[0] else json.dumps({"generalDiagnostics": []}), "")
        r = vibecode({"task_id": "T-G", "spec": "s", "acceptance": ["a"], "target_path": "nox/spec/x/tg.py"}, svc, Path(tempfile.mkdtemp()), tester=lambda p: True, gate_runner=gr)
        self.assertEqual(r["gates"], "FAIL"); self.assertIn("GATES_FAIL", r["findings"]); self.assertNotEqual(r["verdict"], "PASS")
    def test_diff_blast_radius(self):
        make_env(); from nox.orch import vibecode as vc
        svc, fb = make_services(); fb.generate = lambda model, prompt, **kw: "```python\n" + "\n".join(f"X{i} = {i}" for i in range(vc.MAX_DIFF_LINES + 5)) + "\n```"
        r = vc.vibecode({"task_id": "T-B", "spec": "s", "acceptance": [], "target_path": "nox/spec/x/big.py"}, svc, Path(tempfile.mkdtemp()))
        self.assertIn("DIFF_TOO_LARGE", r["findings"]); self.assertNotEqual(r["verdict"], "PASS")


if __name__ == "__main__": unittest.main()
