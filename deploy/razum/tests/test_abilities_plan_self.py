# -*- coding: utf-8 -*-
import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import abilities_plan as P, abilities_self as S

class TP(unittest.TestCase):
    def test_M071(self):
        p = P.PlanState(); p.run("a", {"x": 1}); p.run("b", {"y": 2, "x": 5}, ok=False)
        self.assertEqual(p.state, {"x": 1}); self.assertIn("a", p.done); self.assertEqual(p.journal[0]["keys"], ["x", "y"])
    def test_M072(self):
        b = P.BranchPlan("поставщик", {"да": ["заказ"], "нет": ["другой"]}); r = b.deliver("да"); self.assertEqual((r["active"], r["inactive"]), ("да", ["нет"])); self.assertIsNone(b.deliver("??")["active"])
    def test_M073(self):
        r = P.ready_steps([{"name": "publish", "needs": ["report.pdf"]}, {"name": "draft", "needs": []}], []); self.assertEqual([x["state"] for x in r], ["deferred", "ready"])
        self.assertEqual(P.ready_steps([{"name": "publish", "needs": ["report.pdf"]}], ["report.pdf"])[0]["state"], "ready")
    def test_M074(self):
        r = P.simulate_memory([{"step": "load A", "load": 40}, {"step": "load B", "load": 50}], 80); self.assertEqual((r["conflict"], r["at_step"]), (True, "load B"))
        self.assertFalse(P.simulate_memory([{"step": "A", "load": 40, "unload": 40}, {"step": "B", "load": 50}], 80)["conflict"])
    def test_M077(self):
        t = [{"name": "x", "due": 1, "goal": "g2"}, {"name": "y", "due": 1, "goal": "g1"}, {"name": "z", "due": 2, "goal": "g1"}]
        self.assertEqual(P.pick_priority(t, {"g1"}), {"chosen": "y", "basis": "закреплено владельцем"})
    def test_M079(self):
        r = P.cost_variance({"a": 10, "b": 10}, {"a": 11, "b": 25}); self.assertEqual((r["overrun_source"], r["total_delta"]), ("b", 16))
    def test_M080(self):
        r = P.review_order([{"step": "use", "uses": ["cfg"]}, {"step": "mk", "makes": ["cfg"]}]); self.assertFalse(r["ok"]); self.assertEqual(r["issues"][0]["problem"], "создаётся позже")
        self.assertTrue(P.review_order([{"step": "mk", "makes": ["cfg"]}, {"step": "use", "uses": ["cfg"]}])["ok"])
    def test_M082(self):
        self.assertTrue(P.deadline_display("2026-06-01T10:00:00Z", "Europe/Moscow").startswith("2026-06-01T13:00"))
        self.assertTrue(P.deadline_display("2026-06-01T10:00:00Z", "Europe/Moscow", "local").startswith("2026-06-01T10:00"))
    def test_M086(self):
        r = P.goal_conflict([(10, 50), (5, 20)], 30, 8); self.assertTrue(r["conflict"]); self.assertEqual(r["best_within_cap"], (5, 20)); self.assertFalse(P.goal_conflict([(10, 20)], 30, 8)["conflict"])
    def test_M087(self):
        r = P.progress(["report"], [], ["a", "b", "c"]); self.assertEqual(r["percent"], 0); self.assertEqual(P.progress(["report"], ["report"])["percent"], 100)
    def test_M088(self):
        self.assertTrue(P.should_stop(3, False, 9999)["stop"]); self.assertFalse(P.should_stop(3, True, 0)["stop"]); self.assertFalse(P.should_stop(2, False, 0)["stop"])
    def test_M089(self):
        r = P.suggest_next({"name": "T"}, ["x"]); self.assertEqual((r["status"], r["suggestions"][0]["state"], r["suggestions"][0]["started"]), ("closed", "proposed", False))
    def test_M090(self):
        r = P.monitor([{"name": "s1", "due": 5, "output": None, "heartbeat": True}, {"name": "s2", "due": 5, "output": "f"}], 9); self.assertEqual([x["late"] for x in r], [True, False])
    def test_M091(self):
        r = P.dod({"tests": True, "docs": True, "review": False}, ["tests", "docs", "review"]); self.assertFalse(r["done"]); self.assertEqual(r["open_items"], ["review"])
    def test_M092(self):
        s = P.schedule({"r1": (3, []), "r2": (2, []), "cmp": (1, ["r1", "r2"])}); self.assertEqual((s["r1"][0], s["r2"][0]), (0, 0)); self.assertEqual(s["cmp"], (3, 4))
    def test_M093(self):
        self.assertEqual(P.resource_plan({"a": (40, 5), "b": (30, 5)}, 80, 2)["mode"], "parallel")
        r = P.resource_plan({"a": (60, 5), "b": (50, 5)}, 80, 2); self.assertEqual((r["mode"], r["total"]), ("sequential", 12))
    def test_M094(self):
        r = P.choose_executors([{"name": "loc", "local": True}, {"name": "cloud", "local": False}], {"local_only": True}); self.assertEqual((r["allowed"], r["excluded"]), (["loc"], ["cloud"]))

class TS(unittest.TestCase):
    def test_M031(self):
        pr = [(0.9, True)] * 9 + [(0.9, False)] + [(0.1, False)] * 9 + [(0.1, True)]
        r = S.ece(pr); self.assertEqual(r["ece"], 0.0); r2 = S.ece([(0.9, False)] * 10); self.assertAlmostEqual(r2["ece"], 0.9)
    def test_M035(self):
        rows = [{"solvable": False, "answered": True}, {"solvable": False, "answered": False}, {"solvable": True, "answered": False}, {"solvable": True, "answered": True}]
        r = S.abstention_report(rows); self.assertEqual((r["wrong_guess_rate"], r["unjustified_refusal_rate"]), (0.5, 0.5))
    def test_M038(self):
        b = S.Beliefs(); b.add("люблю тёмную тему", "owner_statement", "chat"); b.add("t=21", "sensor", "s1"); b.add("прогноз", "computed", "m")
        self.assertEqual(len(b.by_kind("sensor")), 1)
        with self.assertRaises(ValueError): b.add("x", "слухи", "?")
    def test_M040(self):
        one = S.bayes_update(0.5, [{"lr": 4, "group": "s1"}])["posterior"]
        dup = S.bayes_update(0.5, [{"lr": 4, "group": "s1"}, {"lr": 4, "group": "s1"}])["posterior"]; ind = S.bayes_update(0.5, [{"lr": 4, "group": "s1"}, {"lr": 4, "group": "s2"}])["posterior"]
        self.assertEqual(one, dup); self.assertGreater(ind, one)
    def test_M097_M098(self):
        c = S.CapMap(); c.add("ocr", ["vision"]); c.add("chat", ["llm"]); self.assertEqual(c.disable("vision"), ["ocr"])
        c.add_tool("READ-A", "read"); c.add_tool("WRITE-B", "write", enabled=False); self.assertEqual(c.executable(), ["READ-A"])
        self.assertEqual(c.call("WRITE-B")["status"], "EXCLUDED"); self.assertEqual(c.tools["WRITE-B"]["calls"], 0)
    def test_M099(self):
        r = S.role_report({"instances": {"i1": "glm-5"}, "roles": {"critic": "i1", "planner": "i1"}}); self.assertEqual(r, {"glm-5": ["critic", "planner"]})
    def test_M100(self):
        v = S.IdentityVersions(); v.register("ad1", {"v": 1}); v.register("ad2", {"v": 2}); self.assertEqual(v.restore("ad1"), {"v": 1})
    def test_M102(self):
        j = S.Journal(); j.observe("sensor: 5", "NOX"); j.observe("предлагаю удалить", "user"); self.assertEqual(j.own_observations(), ["sensor: 5"])
    def test_M103(self):
        d = tempfile.mkdtemp(); c = S.Checkpoint(d + "/s.json"); self.assertTrue(c.save({"v": 1}))
        c.save({"v": 2}, crash_before_commit=True); self.assertEqual(c.load(), {"v": 1})     # падение до коммита -> целиком v1
        self.assertTrue(c.save({"v": 2})); self.assertEqual(c.load(), {"v": 2})
        import json; dd = json.load(open(c.p)); dd["body"] = dd["body"].replace("2", "3"); json.dump(dd, open(c.p, "w")); self.assertEqual(c.load()["status"], "HASH_MISMATCH")
if __name__ == "__main__": unittest.main()
