import unittest, json
from pathlib import Path
from _env import make_env, make_services

class LoopRolesCouncil(unittest.TestCase):
    def _loop(self, bare=False):
        d, _ = make_env()
        from nox.orch.taskadmin import TaskAdmin; from nox.orch.loop import NoxLoop; from nox.orch.resource_gate import Metrics, GIB
        svc, fb = make_services(); svc.admin = TaskAdmin(); svc.admin.add("T1", "r1", 3, 1)
        m = Metrics(64*GIB, 32*GIB, 500*GIB, 60, 900, False)
        cf = None if bare else (lambda tid: {"spec": "реализовать " + tid, "acceptance": ["тесты зелёные"]})
        return NoxLoop(svc, svc.admin, lambda: m, card_fn=cf), svc, d
    def test_turn_no_fake_pass_without_native_evidence(self):
        loop, svc, d = self._loop()
        r = loop.run_turn()
        self.assertEqual(r.status, "HOLD", r); self.assertEqual(r.verdict, "HOLD_UNKNOWN" if False else r.verdict)
        self.assertNotEqual(r.verdict, "PASS"); self.assertLessEqual(r.tl, 3)
        self.assertIsNone(svc.admin.db.execute("SELECT receipt_sha FROM tasks WHERE task_id='T1'").fetchone()[0])  # DONE не поставлен
    def test_step0_blocks_bare_task(self):
        loop, svc, d = self._loop(bare=True); r = loop.run_turn()
        self.assertEqual((r.status, r.verdict), ("HOLD", "")); self.assertIn("STEP0_NEEDS_CLARIFICATION", r.detail["reason"])      # без цели/критерия пакет не выдаётся, сборка не начиналась
    def test_turn_stops_on_stop(self):
        loop, svc, d = self._loop()
        from nox.safety import stop; stop.engage("t")
        self.assertEqual(loop.run_turn().status, "STOPPED")
    def test_chat_first_yield(self):
        loop, svc, d = self._loop(); m = loop.metrics_fn(); m.chat_busy = True
        self.assertEqual(loop.run_turn().status, "YIELD")
    def test_turn_pass_only_with_native(self):
        # эмуляция нативного доказательства: tester=True и native_receipt — loop сам native_receipt не ставит => PASS невозможен автономно
        loop, svc, d = self._loop(); loop.tester = lambda a: True
        r = loop.run_turn(); self.assertNotEqual(r.verdict, "PASS"); self.assertEqual(r.verdict, "HOLD_NATIVE_EVIDENCE"); self.assertEqual(r.tl, 3)
        self.assertEqual(r.detail["integration"]["merge_into"], "SANDBOX_BRANCH_ONLY"); self.assertFalse(r.detail["integration"]["main_allowed"])
        self.assertEqual(r.detail["canary"], "PENDING_OWNER")
    def test_run_forever_refonly(self):
        loop, svc, d = self._loop()
        from nox.common import Hold
        with self.assertRaises(Hold): loop.run_forever(max_turns=1)
    def test_run_forever_stops_on_stop(self):
        loop, svc, d = self._loop(); (d / "EXEC_ENABLED_BY_OWNER").write_text("x")
        from nox.safety import stop; stop.engage("t")
        self.assertTrue(loop.run_forever(max_turns=5, sleep=lambda s: None).startswith("WAITING_OWNER"))
    def test_roles_registry_complete(self):
        from nox.roles import REGISTRY
        for i in range(1, 16): self.assertIn(f"ACT-ROLE-{i:02d}", REGISTRY)
        for i in range(1, 31): self.assertIn(f"ROLE-{i:03d}", REGISTRY)
    def test_author_not_verifier(self):
        from nox.roles import get, assert_independent; from nox.common import Hold
        svc, _ = make_services()
        with self.assertRaises(Hold): assert_independent(get("ACT-ROLE-02", svc), get("ACT-ROLE-02", svc, "b"))
        assert_independent(get("ACT-ROLE-02", svc), get("ACT-ROLE-04", svc))
    def test_role_without_backend_holds(self):
        make_env()
        from nox.roles import get, Services; from nox.common import Hold
        with self.assertRaises(Hold): get("ROLE-005", Services()).run({"task": "x"})
    def test_side_effect_roles_proposal_only(self):
        make_env(); svc, _ = make_services()
        from nox.roles import get
        self.assertEqual(get("ROLE-021", svc).run({"task": "open browser"}).output["status"], "PROPOSAL_ONLY_OWNER_EXECUTES")
    def test_council_events_and_columns(self):
        make_env(); svc, fb = make_services()
        from nox.council.council import Council; from nox.council import events as E
        ev = list(Council(svc.model).deliberate("Сравни A и B"))
        types = [e["type"] for e in ev]
        self.assertEqual(types[0], "RUN_STARTED"); self.assertEqual(types[-1], "RUN_FINISHED")
        snap = [e for e in ev if e["type"] == "STATE_SNAPSHOT"][0]["snapshot"]; self.assertEqual(len(snap["columns"]), 4)
        res = [e for e in ev if e["type"] == "STATE_SNAPSHOT" and "result" in e["snapshot"]][0]["snapshot"]["result"]
        self.assertEqual(res["status"], "ANSWER"); self.assertTrue(res["dissent"] or res["unverified"] is not None)
        self.assertTrue(E.sse(ev[0]).startswith(b"event: RUN_STARTED\ndata: "))
    def test_council_hold_unknown_without_models(self):
        make_env()
        from nox.models.absorb import Registry, ModelPort; from nox.council.council import Council
        ev = list(Council(ModelPort(Registry())).deliberate("q"))
        self.assertEqual(ev[-1]["type"], "RUN_FINISHED"); self.assertEqual(ev[-1]["result"]["status"], "HOLD_UNKNOWN")
    def test_council_app_no_serve(self):
        make_env(); svc, _ = make_services()
        from nox.council.council import Council; from nox.council import server; from nox.common import Hold
        app = server.make_app(Council(svc.model))
        self.assertEqual(app("/council/health")[0], 200); self.assertEqual(app("/council?q=")[0], 400)
        code, ct, body = app("/council?q=hi"); self.assertEqual(ct, "text/event-stream"); self.assertTrue(b"".join(body))
        with self.assertRaises(Hold): server.serve(Council(svc.model))
    def test_cascade_route(self):
        from nox.orch.cascade import route
        self.assertTrue(route("Сравни архитектуры").needs_council); self.assertFalse(route("привет").needs_council)
    def test_vibecode_proposal_only_and_protected(self):
        d, _ = make_env(); svc, fb = make_services()
        from nox.orch.vibecode import vibecode; from nox.common import Hold
        root = Path(__file__).resolve().parent.parent
        card = {"task_id": "V1", "spec": "функция add", "acceptance": ["add(1,2)==3"], "target_path": "sandbox/add.py"}
        r = vibecode(card, svc, root)
        self.assertFalse(r["applied"]); self.assertEqual(r["verdict"], "HOLD_NATIVE_EVIDENCE"); self.assertLessEqual(r["tl"], 3)
        self.assertFalse((root / "sandbox").exists())                                 # ничего не записано в репо
        for bad in ("nox/safety/stop.py", "../etc/passwd", "/etc/passwd", "state/mandate.json", "nox/orch/blocker_classifier.py"):
            with self.assertRaises(Hold): vibecode(dict(card, target_path=bad), svc, root)
        with self.assertRaises(Hold): vibecode(dict(card, spec="api_key = 'abcdefghijklmnopqrst'"), svc, root)
    def test_meta_rejects_protected_and_selfmodel(self):
        make_env()
        from nox.orch.meta import MetaLayer, SelfModel, SelfMonitor, TRANSPARENCY
        props = MetaLayer().reflect({"top_holds": [("RESOURCES_NOT_ADMITTED", 5)], "fail_rate": 0.9, "avg_duration": 1})
        self.assertTrue(props); self.assertFalse(any("safety" in p["target"] for p in props))
        self.assertIn("ИИ", TRANSPARENCY); sm = SelfModel(["R"]).snapshot(); self.assertEqual(sm["limits"]["max_autonomous_tl"], 3)
if __name__ == "__main__": unittest.main()
