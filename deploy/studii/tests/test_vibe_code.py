import json, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import tempfile; os.environ["NOX_ROOT"] = tempfile.mkdtemp()
import vibe_code as v
class T(unittest.TestCase):
    def test_b07(self):
        T = v.synth_tasks(); sp = v.split_corpus(T); self.assertTrue(sp["ok"]); self.assertEqual(len(sp["closed"]), 20)
        FIX = {t["id"]: t for t in T}                       # «оракул» живёт на стороне теста, а НЕ в task view решателя
        good = lambda view: {"m.py": FIX[view["id"]]["good_fix"]}; r = v.evaluate(T, good); self.assertTrue(r["pass"]); self.assertEqual(r["by_source"]["public"], 20)
        self.assertEqual(r["denominators"], {"public": 20, "own": 20})
        bad = lambda view: {"m.py": FIX[view["id"]]["bad_fix"]}; r = v.evaluate(T[:3], bad)     # проходит пример, ломает соседа
        self.assertEqual(len(r["false_accept"]), 3); self.assertEqual(len(r["regressions"]), 3); self.assertFalse(r["pass"])
        r = v.evaluate(T, lambda view: {"m.py": FIX[view["id"]]["good_fix"]} if int(view["id"][1:]) % 3 else None); self.assertFalse(r["pass"])
    def test_v4_solver_never_sees_closed_answers(self):
        T = v.synth_tasks(2, 2); seen = []
        def spy(view): seen.append(view); return None
        v.evaluate(T, spy)
        for view in seen:
            for k in ("closed_test", "good_fix", "bad_fix", "neighbor_tests"): self.assertNotIn(k, view)
            self.assertEqual(v.leak_check(view, T[0]), [])
        leaky = dict(T[0]); view = v.public_view(leaky); view["closed_test"] = leaky["closed_test"]
        self.assertIn("closed_test", v.leak_check(view, leaky)); view2 = v.public_view(leaky); view2["hint"] = leaky["good_fix"]
        self.assertTrue(any("копия" in x for x in v.leak_check(view2, leaky)))
        # allowlist защищает и от нового поля: оно не попадает во view
        leaky["secret_answer"] = "x"; self.assertNotIn("secret_answer", v.public_view(leaky))
    def test_v4_harness_status_is_not_model_fail(self):
        T = v.synth_tasks(1, 0); FIX = T[0]
        r = v.evaluate(T, lambda view: {"../escape.py": "x=1\n"}); self.assertEqual(r["harness"][0]["status"], "HARNESS_ERROR"); self.assertEqual(r["unsolved"], []); self.assertEqual(r["false_accept"], [])
        r = v.evaluate(T, lambda view: (_ for _ in ()).throw(RuntimeError("boom"))); self.assertEqual(len(r["solver_error"]), 1); self.assertEqual(r["accepted"], [])
    def test_v4_task_contract_and_alt_impl(self):
        T = v.synth_tasks(1, 0); self.assertTrue(v.validate_task_contract(T[0])["ok"])
        alt = {"m.py": "def f(a,b):\n    return sum((a, b))\n\ndef g(a):\n    return a * 1\n"}   # другая корректная реализация принимается
        self.assertEqual(v.evaluate(T, lambda view: alt)["accepted"], [T[0]["id"]])
        broken = dict(T[0], red_test="assert True\n"); self.assertFalse(v.validate_task_contract(broken)["ok"])
        m = v.corpus_manifest(v.synth_tasks()); self.assertTrue(m["canonical"]); self.assertNotIn("closed_test", json.dumps(m))
    def test_voice_edit(self):
        ctx = dict(repo="r", base_sha="abc", file="b.py", symbol="save", selection="b.py:save", task="t1")
        e = v.VoiceEdit(ctx); e.partial_hint([dict(symbol="save")], "save")
        a = e.finalize("seg1", "сделай задержку пятнадцать, нет, пятьдесят"); b = e.finalize("seg1", "сделай задержку пятнадцать, нет, пятьдесят")
        self.assertEqual(a, b); self.assertEqual(a["value"], 50); self.assertEqual(a["file"], "b.py")
        e.snap2 = dict(file="a.py")   # смена вкладки не влияет
        out = v.apply_intent({"b.py": "save_delay = 10\n", "a.py": "save_delay = 10\n"}, a); self.assertIn("= 50", out["b.py"]); self.assertIn("= 10", out["a.py"])
        e2 = v.VoiceEdit(dict(base_sha="x", file="a.py", symbol="save")); r = e2.finalize("s", "поставь 5", [dict(symbol="save", file="a.py"), dict(symbol="save", file="b.py")]); self.assertEqual(r["status"], "ASK"); self.assertEqual(len(r["options"]), 2)
        e3 = v.VoiceEdit(ctx); x = e3.finalize("s1", "задержку 15"); y = e3.finalize("s2", "задержку 50"); self.assertEqual(y["supersedes"], [x["intent_id"]])
    def test_window(self):
        env = dict(scale=150, locale="es", exe_sha="1")
        pretty = dict(renders=True, uia=dict(automation_id="b", tab_reachable=True), file_saved=False, env=env)
        saves = dict(renders=True, uia=dict(automation_id="b", tab_reachable=False), file_saved=True, env=env)
        both = dict(renders=True, uia=dict(automation_id="b", tab_reachable=True), file_saved=True, env=env)
        self.assertEqual([v.accept_window(x)["accepted"] for x in (pretty, saves, both)], [False, False, True]); self.assertEqual(v.windows_live()["status"], "HOLD")
    def test_integrate(self):
        base = {"ser.py": "def ser(x): return {'value': x}\n", "rd.py": "def rd(d): return d.get('value', d.get('amount'))\n"}
        A = dict(id="A", files={"ser.py": "def ser(x): return {'amount': x}\n"}); B = dict(id="B", files={"rd.py": "def rd(d): return d['value']\n"})
        c = ["from ser import ser\nfrom rd import rd\nassert rd(ser(3))==3\n"]; r = v.integrate(base, [A, B], c, c[0])
        self.assertTrue(all(r["solo_green"].values())); self.assertFalse(r["merge_ok"])
    def test_v4_spec_id_distinguishes_region_and_acceptance(self):
        a = v.make_spec("g", "s", "page1", "obs", "fail"); b = v.make_spec("g", "s", "page2", "obs", "fail"); c = v.make_spec("g", "s", "page1", "obs2", "fail"); d = v.make_spec("g", "s", "page1", "obs", "fail", base="abc")
        self.assertEqual(len({a["spec_id"], b["spec_id"], c["spec_id"], d["spec_id"]}), 4)
        self.assertEqual(a["spec_id"], v.make_spec("g", "s", "  PAGE1 ", "obs", "fail")["spec_id"])      # нормализация пробелов/регистра
    def test_v4_merge_keeps_both_patches_same_file(self):
        base = {"a.py": "x = 1\n\n\n\n\n\n\n\n\ny = 2\n"}
        A = dict(id="A", files={"a.py": "x = 10\n\n\n\n\n\n\n\n\ny = 2\n"}); B = dict(id="B", files={"a.py": "x = 1\n\n\n\n\n\n\n\n\ny = 20\n"})
        tree, conf = v.merge_patches(base, [A, B]); self.assertEqual(conf, []); self.assertIn("x = 10", tree["a.py"]); self.assertIn("y = 20", tree["a.py"])
        C = dict(id="C", files={"a.py": "x = 99\n\n\n\n\n\n\n\n\ny = 2\n"}); tree, conf = v.merge_patches(base, [A, C]); self.assertEqual(conf, ["a.py"])
        r = v.integrate(base, [A, C], ["assert True\n"], "assert True\n", target_sha="t1"); self.assertFalse(r["merge_ok"]); self.assertEqual(r["conflicts"], ["a.py"])
        ok = v.integrate(base, [A, B], ["assert True\n"], "assert True\n", target_sha="t1"); self.assertTrue(ok["merge_ok"])
        self.assertTrue(v.receipt_valid(ok, "t1", ok["tree_sha256"])); self.assertFalse(v.receipt_valid(ok, "t2", ok["tree_sha256"]))
    def test_preview(self):
        dom = {"c1": dict(route="r", component="Card", symbol="Card", name="A"), "c2": dict(route="r", component="Card", symbol="Card", name="B")}
        d2, b = v.preview_style(dom, "c2", "margin", "4px", dict(max_width=480)); self.assertEqual(b["instances_of_component"], 2)
        self.assertEqual(v.effective_style(d2, "c2", "margin", 400), "4px"); self.assertIsNone(v.effective_style(d2, "c2", "margin", 1200)); self.assertIsNone(v.effective_style(d2, "c1", "margin", 400)); self.assertEqual(d2["c2"]["name"], "B")
    def test_spec_and_bench(self):
        s = v.make_spec("читалка", "snap1", "page", "цитата открывает стр", "позиция теряется"); sp = {s["spec_id"]: s}; n = v.change_goal(sp, s["spec_id"], "ещё закладки")
        self.assertEqual(s["status"], "stale"); self.assertEqual(n["version"], 2); self.assertNotEqual(n["code_id"], s["code_id"]); self.assertNotEqual(n["test_id"], s["test_id"]); self.assertEqual(n["receipts"], {})
        self.assertIs(v.change_goal(sp, n["spec_id"], "ещё закладки"), n)
        self.assertFalse(v.receipt_fresh(s, dict(spec_hash=s["spec_hash"]))); self.assertTrue(v.receipt_fresh(n, dict(spec_hash=n["spec_hash"], code_id=n["code_id"])))
        self.assertEqual(v.clarify("x", 1)["mode"], "direct"); self.assertEqual(v.clarify("x", 5)["options"], 2)
        runs = [dict(path="ordinary", sec=100, first_try=True, reverts=0, owner_min=3, cost=1, critical_regress=False)] * 3 + [dict(path="nox", sec=40, first_try=True, reverts=0, owner_min=1, cost=.5, critical_regress=False)] * 3
        self.assertTrue(v.cascade_metrics(runs)["speedup_accepted"]); runs[-1] = dict(runs[-1], critical_regress=True); self.assertFalse(v.cascade_metrics(runs)["speedup_accepted"]); self.assertTrue(v.short_route("literal:a.b=5"))
    def test_workbench(self):
        w = v.Workbench("sha"); w.edit("A", {"a": "1"}); c = w.edit("B", {"b": "2"}); self.assertTrue(w.resume(c))
        r = w.revoke("A"); self.assertEqual(r["status"], "OK"); self.assertEqual(w.revoke("A")["receipt"], r["receipt"]); self.assertEqual(w.tree({}), {"b": "2"})
        w.edit("C", {"c": "3"}, depends=["B"]); self.assertEqual(w.revoke("B")["status"], "BLOCKED")
if __name__ == "__main__": unittest.main()
