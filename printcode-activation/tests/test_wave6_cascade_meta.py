"""WAVE-6: cascade (direct/bringup/rollback), meta (self-model, monitor, reflect/cycle), sandbox, janitor, supervisor — ветки отказа. TL1/TL2."""
import shutil, unittest
from pathlib import Path
from _env import make_env
from nox.common import Hold


class Cascade(unittest.TestCase):
    def setUp(self): self.d, self.key = make_env()
    def test_route_and_direct(self):
        from nox.orch import cascade
        self.assertEqual(cascade.route("сколько будет 2+2").route, "direct"); self.assertEqual(cascade.route("Сравни два варианта").route, "council"); self.assertEqual(cascade.route("x" * 301).route, "council")
        ev = list(cascade.Cascade(None, direct=lambda q: "ответ").run("привет")); kinds = [e.get("type") for e in ev]
        self.assertIn("TEXT_MESSAGE_CONTENT", kinds); self.assertEqual(kinds[-1], "RUN_FINISHED")
        def boom(q): raise Hold("HOLD_X")
        ev = list(cascade.Cascade(None, direct=boom).run("привет")); self.assertEqual(ev[-1].get("type"), "RUN_ERROR"); self.assertEqual(ev[-1].get("code"), "HOLD")
    def test_bringup_order_rollback_and_gates(self):
        from nox.orch.cascade import Layer, ordered_bringup, plan
        calls, stops = [], []
        mk = lambda n, ok=True: Layer(n, (f"nox_{n}",), lambda: ok)
        self.assertEqual([l.name for l in plan([mk("bridge"), mk("body"), mk("zzz"), mk("brain")])], ["body", "brain", "bridge", "zzz"])
        with self.assertRaises(Hold): ordered_bringup([mk("body")], lambda s: 0, lambda s: 0)            # без флага владельца — отказ
        (self.d / "EXEC_ENABLED_BY_OWNER").write_text("x")
        r = ordered_bringup([mk("brain"), mk("body")], lambda s: calls.append(s) or 0, stops.append); self.assertEqual((r.ok, calls), (True, ["nox_body", "nox_brain"]))
        calls.clear(); r = ordered_bringup([mk("body"), mk("brain", ok=False)], lambda s: calls.append(s) or 0, stops.append, health_tries=2); self.assertEqual((r.ok, r.failed_layer, r.rolled_back), (False, "brain", ["nox_brain", "nox_body"]))
        r = ordered_bringup([mk("body"), mk("brain")], lambda s: 1 if s == "nox_brain" else 0, lambda s: 0); self.assertEqual((r.ok, r.failed_layer, r.rolled_back), (False, "brain", ["nox_body"]))
        (self.d / "STOP").write_text("x")
        with self.assertRaises(Hold): ordered_bringup([mk("body")], lambda s: 0, lambda s: 0)


class Meta(unittest.TestCase):
    def setUp(self): self.d, self.key = make_env()
    def test_selfmodel_monitor(self):
        from nox.orch import meta
        s = meta.SelfModel(["R1"], lambda: 3).snapshot(); self.assertEqual((s["limits"]["max_autonomous_tl"], s["limits"]["protected_core"], s["ladder_step"], s["state"]["stopped"]), (3, "RO", 3, False)); meta.SelfModel(["R1"]).persist(); self.assertTrue((self.d / "self_model.json").exists())
        (self.d / "STOP").write_text("x"); self.assertTrue(meta.SelfModel([]).snapshot()["state"]["stopped"]); (self.d / "STOP").unlink()
        m = meta.SelfMonitor(window=10); [m.record("ERROR", 1.0, "") for _ in range(6)]; self.assertIn("HIGH_FAIL_RATE", m.anomalies())
        m = meta.SelfMonitor(); [m.record("HOLD", 400, "HOLD_X") for _ in range(6)]; a = m.anomalies(); self.assertTrue({"MOSTLY_HOLD", "REPEATED_HOLD:HOLD_X"} <= set(a)); self.assertEqual(m.stats()["top_holds"], [("HOLD_X", 6)])
        self.assertEqual(meta.SelfMonitor().anomalies(), [])
    def test_reflect_and_cycle(self):
        from nox.orch import meta
        st = {"top_holds": [("HOLD_X", 4), ("HOLD_mandate", 3)], "fail_rate": 0.5, "avg_duration": 400}
        out = meta.MetaLayer().reflect(st); tg = [p["target"] for p in out]; self.assertIn("nox/heal/retry.py", tg); self.assertIn("nox/orch/worker.py", tg); self.assertEqual(sum(t == "nox/orch/loop.py" for t in tg), 1)   # «mandate» в тексте — отсечено
        from unittest import mock
        with mock.patch("nox.safety.protected_core.is_protected", lambda t: t == "nox/orch/loop.py"): out2 = meta.MetaLayer().reflect({"top_holds": [("HOLD_Y", 5)]})
        self.assertEqual(out2, [])                                                                  # цель стала защищённой -> предложение отброшено
        self.assertTrue(list((self.d / "proposals").glob("meta_*.json"))); self.assertEqual(meta.MetaLayer().reflect({}), [])
        got = []; res = meta.ImprovementCycle(lambda c: got.append(c) or {"status": "PROPOSED"}).run(out + [{"pid": "p9", "target": "nox/safety/stop.py", "change": "c", "rationale": "r"}])
        self.assertEqual(res[-1], {"pid": "p9", "status": "REJECTED_PROTECTED"}); self.assertEqual(len(got), len(out)); self.assertTrue(got[0]["task_id"].startswith("META-"))


class Misc(unittest.TestCase):
    def setUp(self): self.d, self.key = make_env()
    @unittest.skipUnless(shutil.which("unshare"), "unshare")
    def test_sandbox(self):
        from nox.safety import sandbox
        with self.assertRaises(Hold): sandbox.run_isolated(["true"], {})
        (self.d / "EXEC_ENABLED_BY_OWNER").write_text("x")
        for bad in ("true", ["a", 1]):
            with self.assertRaises(Hold): sandbox.run_isolated(bad, {})
        for p in ("/etc/x", "../x"):
            with self.assertRaises(Hold): sandbox.run_isolated(["true"], {p: "x"})
    def test_supervisor_apply_gates(self):
        from nox.heal import supervisor
        with self.assertRaises(Hold): supervisor.step({}, {}, apply=True)
        (self.d / "EXEC_ENABLED_BY_OWNER").write_text("x"); (self.d / "STOP").write_text("x")
        with self.assertRaises(Hold) as c: supervisor.step({}, {}, apply=True)
        self.assertIn("HEAL_GUARD", str(c.exception))
    def test_special_roles(self):
        from nox.roles import base, passport_roles as pr
        from nox.roles.base import Services
        r = base.get("ROLE-013").run({"task": "def f(:\n"}); self.assertEqual(r.output["result"]["verdict"], "FAIL")
        r = base.get("ROLE-013").run({"task": {"code": "x = 1\n"}}); self.assertEqual(r.output["result"]["verdict"], "HOLD_NATIVE_EVIDENCE")     # PASS без нативных тестов не выдаётся
        self.assertEqual(base.get("ROLE-029").run({}).output["result"], {"allow": True, "mode": "RUN", "reason": ""}); (self.d / "STOP").write_text("x"); o = base.get("ROLE-029").run({}).output["result"]; self.assertEqual((o["allow"], o["mode"]), (False, "STOPPED"))
        self.assertEqual(base.get("ROLE-001").run({"task": "цель"}).output["result"]["queue_via"], "ROLE-002")
        with self.assertRaises(Hold): base.get("ROLE-002", Services()).run({})                       # нет admin -> SERVICE_MISSING
        with self.assertRaises(Hold): base.get("ROLE-028", Services()).run({})
        self.assertIn("ROLE-013", pr.all_role_ids())


if __name__ == "__main__": unittest.main()
