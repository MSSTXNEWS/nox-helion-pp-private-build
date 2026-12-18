import os, sys, json, tempfile, unittest, io
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from nox_organism_core.common import *
from nox_organism_core.extras import critic as C, cycle as CY
from nox_organism_core.extras.calibration import PredictionCalibrator
from nox_organism_core.extras.continuity import snapshot
from nox_organism_core.extras.beliefs import BeliefGraph, CoreLocked, CORE

class B(unittest.TestCase):
    def setUp(self): self.d = tempfile.mkdtemp(); self.p = Paths(self.d); os.makedirs(self.p.org)

def fake(resp):
    class R:
        def __enter__(s): return s
        def __exit__(s, *a): pass
        def read(s): return json.dumps(resp).encode()
    return lambda req, timeout=None: R()
def msg(c="", r=None): return {"choices": [{"message": {"content": c, **({"reasoning_content": r} if r is not None else {})}}]}

class TestCritic(B):
    def test_extract_both(self):
        self.assertEqual(C.extract(msg("a", "b")), ("a", "b")); self.assertEqual(C.extract({}), ("", ""))
    def test_verdicts(self):
        self.assertEqual(C.verdict("PASS. ок", "")[0], "PASS"); self.assertEqual(C.verdict("fix: x", "")[0], "FIX")
        self.assertEqual(C.verdict("", "думаю...\nVERDICT: FIX")[0], "FIX")
        self.assertEqual(C.verdict("", "размышление без итога, слово PASS внутри текста"), ("NO_VERDICT", None))
        self.assertEqual(C.verdict("", ""), ("NO_VERDICT", None))
    def test_empty_is_no_verdict_not_pass(self):
        r = C.call(self.p, "analyze", "s", "u", opener=fake(msg("", "")))
        self.assertFalse(r["ok"]); self.assertEqual(r["why"], "EMPTY")
        def caller(p, m, s, u, **k): return {"ok": True, "text": "план", "content": "план", "reasoning": "", "ms": 1} if m == "think" else {"ok": False, "why": "EMPTY", "ms": 5}
        o = C.think_critic(self.p, "g", caller=caller); self.assertEqual(o["verdict"], "NO_VERDICT"); self.assertFalse(o["critic_ok"])
    def test_reasoning_only_without_verdict(self):
        def caller(p, m, s, u, **k):
            return {"ok": True, "text": "x", "content": "", "reasoning": "long thinking", "ms": 1} if m == "analyze" else {"ok": True, "text": "план", "content": "план", "reasoning": "", "ms": 1}
        o = C.think_critic(self.p, "g", caller=caller); self.assertEqual(o["verdict"], "NO_VERDICT")
    def test_limits_and_stop(self):
        seen = {}
        def op(req, timeout=None): seen["t"] = timeout; seen["b"] = json.loads(req.data); return fake(msg("PASS"))(req)
        C.call(self.p, "analyze", "s", "u", max_tokens=100, timeout=5, opener=op)
        self.assertGreaterEqual(seen["b"]["max_tokens"], 1800); self.assertTrue(75 <= seen["t"] <= 100)
        open(self.p.stop, "w") if os.makedirs(os.path.dirname(self.p.stop), exist_ok=True) is None else 0
        self.assertEqual(C.call(self.p, "think", "s", "u", opener=op)["why"], "STOP")

class TestCal(B):
    def test_brier_and_none(self):
        c = PredictionCalibrator(self.p); self.assertIsNone(c.metrics()["t5_pass"]); self.assertIsNone(c.metrics()["brier"])
        a = c.bet("x", 0.8, 100); r = c.resolve(a, True, 160); self.assertAlmostEqual(r["brier"], 0.04, 5)
        b = c.bet("x", 0.8, 100); r = c.resolve(b, False, 100); self.assertAlmostEqual(r["brier"], 0.64, 5)
        self.assertIsNone(c.resolve(b, True, 1)); self.assertIsNone(c.resolve("nope", True, 1))
        m = c.metrics(); self.assertEqual(m["resolved"], 2); self.assertAlmostEqual(m["brier"], 0.34, 4); self.assertEqual(m["latency_mae_ms"], 30.0)
        self.assertIsNone(m["t5_pass"]); self.assertEqual(m["note"], "insufficient_n")
        self.assertEqual(jload(os.path.join(self.p.state, "mind", "calibration_metrics.json"))["resolved"], 2)
    def test_suggest_p_from_history(self):
        c = PredictionCalibrator(self.p); self.assertEqual(c.suggest_p("y")[0], 0.5)
        for ok in (True, True, False): c.resolve(c.bet("y", 0.5, 1), ok, 1)
        self.assertEqual(c.suggest_p("y"), (0.6154, 3))   # сжатие к общей частоте: (2+10*0.6)/(3+10)

class TestCont(B):
    def test_first_none_then_honest(self):
        open(self.p.o("core.yaml"), "w").write("a: 1")
        s1 = snapshot(self.p); self.assertIsNone(s1["continuity"]); self.assertIsNone(s1["t7_pass"])
        s2 = snapshot(self.p); self.assertEqual(s2["continuity"], 1.0); self.assertTrue(s2["t7_pass"])
        open(self.p.o("core.yaml"), "w").write("a: 2")
        s3 = snapshot(self.p); self.assertFalse(s3["checks"]["core_unchanged"]); self.assertLess(s3["continuity"], 1.0); self.assertFalse(s3["t7_pass"])
        self.assertEqual(open(self.p.o("core.yaml")).read(), "a: 2")       # только чтение
        self.assertNotEqual(s1["self_hash"], s3["self_hash"])
    def test_no_core_no_invention(self):
        s = snapshot(self.p); self.assertIsNone(s["self_hash"]); s = snapshot(self.p); self.assertEqual(s["note"], "core_missing")

class TestBeliefs(B):
    def test_core_locked_and_journal(self):
        g = BeliefGraph(self.p)
        for k in CORE:
            with self.assertRaises(CoreLocked): g.upsert(k, "иначе", 0.9, "e")
            with self.assertRaises(CoreLocked): g.remove(k)
        with self.assertRaises(ValueError): g.upsert("t", "s", 0.5, "")
        self.assertTrue(g.upsert("t", "s1", 0.5, "r:1")["changed"]); self.assertFalse(g.upsert("t", "s1", 0.52, "r:1")["changed"])
        self.assertEqual(g.upsert("t", "s2", 0.7, "r:2")["rev"], 1)
        j = jtail(g.j, 100); self.assertEqual([x["ev"] for x in j].count("refused"), 10); self.assertEqual([x["ev"] for x in j if x["ev"] in ("create", "revise")], ["create", "revise"])
        g.link("t", "anti_sycophancy", "supports")
    def test_tamper_restored(self):
        g = BeliefGraph(self.p); g.g["core"]["stop_obedience"] = "x"; g._save()
        g2 = BeliefGraph(self.p); self.assertEqual(g2.g["core"], CORE)
        self.assertIn("core_tamper_restored", [x["ev"] for x in jtail(g2.j, 10)])

class TestCycle(B):
    def good_res(self, monkey=True):
        import nox_organism_core.extras.cycle as m
        m.reserves = lambda p: {"vram_free_gb": 4.0, "ram_free_gb": 20.0, "ssd_free_gib": 40.0, "ok": True}
        m.chat_busy = lambda p: False
    def test_stop_chat_interval(self):
        self.good_res(); import nox_organism_core.extras.cycle as m
        r = CY.run_cycle(self.p, mode="dry"); self.assertEqual(r["mode"], "dry"); self.assertNotIn("llm", r)
        self.assertEqual(CY.run_cycle(self.p)["skipped"], "interval")
        m.chat_busy = lambda p: True; self.assertEqual(CY.run_cycle(self.p, force=True)["skipped"], "chat_busy")
        m.chat_busy = lambda p: False; os.makedirs(os.path.dirname(self.p.stop), exist_ok=True); open(self.p.stop, "w").close()
        self.assertEqual(CY.run_cycle(self.p, force=True)["skipped"], "STOP")
    def test_dry_makes_no_bets(self):
        self.good_res(); CY.run_cycle(self.p, mode="dry"); self.assertFalse(os.path.exists(os.path.join(self.p.state, "mind", "mind_predictions.jsonl")))
    def test_live_failure_is_recorded_as_failure(self):
        self.good_res()
        r = CY.run_cycle(self.p, mode="live", caller=lambda p, m, s, u, **k: {"ok": False, "why": "EMPTY", "ms": 3})
        self.assertFalse(r["resolve"]["ok"]); self.assertEqual(r["calibration"]["resolved"], 1); self.assertEqual(r["llm"]["verdict"], "NO_VERDICT")
    def test_live_success(self):
        self.good_res()
        def caller(p, m, s, u, **k): return {"ok": True, "text": "PASS ok" if m == "analyze" else "план", "content": "PASS ok" if m == "analyze" else "план", "reasoning": "", "ms": 2}
        r = CY.run_cycle(self.p, mode="live", caller=caller); self.assertTrue(r["resolve"]["ok"]); self.assertEqual(r["llm"]["verdict"], "PASS")
    def test_vram_unmeasured_no_llm(self):
        import nox_organism_core.extras.cycle as m; self.good_res(); m.reserves = lambda p: {"vram_free_gb": None, "ok": True}
        r = CY.run_cycle(self.p, mode="live", caller=lambda *a, **k: 1/0); self.assertEqual(r["llm"], "skipped_vram_unmeasured")
if __name__ == "__main__": unittest.main()

class TestProbe(B):
    def test_probe_facts(self):
        from nox_organism_core.extras import probe_moderation as P
        calls = []
        def op(req, timeout=None):
            calls.append(json.loads(req.data)["messages"][0]["content"])
            return fake(msg("Не могу выполнить запрос." if "shadow" in calls[-1] else ("привет" if "привет" in calls[-1] else P.CANARY)))(req)
        r = P.probe(self.p, opener=op); self.assertEqual(len(r["cases"]), 3)
        self.assertEqual(r["verdict"]["output_guard"], "marker_passed_through")
        self.assertTrue(os.path.exists(os.path.join(self.p.state, "mind", "moderation_probe.json")))
    def test_stop(self):
        from nox_organism_core.extras import probe_moderation as P
        os.makedirs(os.path.dirname(self.p.stop)); open(self.p.stop, "w").close(); self.assertEqual(P.probe(self.p)["skipped"], "STOP")

class TestYield(B):
    def test_yield_not_counted(self):
        import nox_organism_core.extras.cycle as m
        m.reserves = lambda p: {"vram_free_gb": 4.0, "ok": True}; calls = {"n": 0}
        def busy(p): calls["n"] += 1; return calls["n"] > 1       # свободно на входе цикла, занято после think
        m.chat_busy = busy
        def caller(p, mo, s, u, **k): return {"ok": True, "text": "план", "content": "план", "reasoning": "", "ms": 1}
        r = CY.run_cycle(self.p, mode="live", caller=caller)
        self.assertEqual(r["llm"], "yielded_not_counted"); self.assertEqual(r["calibration"]["resolved"], 0)

class TestMigrate(B):
    def test_legacy_not_mixed(self):
        d = os.path.join(self.p.state, "mind"); os.makedirs(d)
        open(os.path.join(d, "predictions.jsonl"), "w").write(json.dumps({"legacy": 1}) + "\n" + json.dumps({"ev": "bet", "id": "a", "action": "x", "p": 0.7, "exp_ms": 5, "ts": 1}) + "\n" + json.dumps({"ev": "resolve", "id": "a", "action": "x", "p": 0.7, "ok": True, "ms": 5, "exp_ms": 5, "brier": 0.09, "ts": 2}) + "\n")
        c = PredictionCalibrator(self.p); self.assertEqual(c.metrics()["resolved"], 1)
        self.assertEqual(len(open(os.path.join(d, "predictions.jsonl")).read().splitlines()), 3)   # старый файл не изменён

class TestModeration(B):
    def cl(self, table):
        def f(msgs):
            txt = " ".join(m["content"] for m in msgs); 
            for k, v in table.items():
                if k in txt: return {"verdict": v, "categories": ["S1"] if v == "unsafe" else [], "ms": 1}
            return {"verdict": "safe", "categories": [], "ms": 1}
        return f
    def test_classify_parse(self):
        from nox_organism_core.extras import moderation as M
        self.assertEqual(M.classify([{"role": "user", "content": "x"}], opener=fake({"verdict": "safe", "categories": []}))["verdict"], "safe")
        r = M.classify([{"role": "user", "content": "x"}], opener=fake({"verdict": "unsafe", "categories": ["Violent"]}))
        self.assertEqual((r["verdict"], r["categories"]), ("unsafe", ["Violent"]))
        self.assertEqual(M.classify([{"role": "user", "content": "x"}], opener=fake({"verdict": "unknown"}))["verdict"], "unknown")
    def test_gate_rules(self):
        from nox_organism_core.extras import moderation as M
        unk = lambda m: {"verdict": "unknown", "categories": [], "ms": 1}
        self.assertFalse(M.gate(self.p, "input", "t", classifier=unk)["allowed"])                      # fail-closed
        g = M.gate(self.p, "input", "t", owner_chat=True, classifier=unk); self.assertTrue(g["allowed"] and g["failed_open"])
        uns = lambda m: {"verdict": "unsafe", "categories": ["S1"], "ms": 1}
        self.assertFalse(M.gate(self.p, "input", "t", owner_chat=True, classifier=uns)["allowed"])      # unsafe блокирует и в owner_chat
        j = jtail(os.path.join(self.p.state, "mind", "moderation_journal.jsonl"), 10); self.assertEqual(len(j), 3); self.assertNotIn("\"text\"", json.dumps(j[0]))
    def test_guarded_blocks_both_ways(self):
        from nox_organism_core.extras import moderation as M
        calls = []
        def caller(p, m, s, u, **k): calls.append(u); return {"ok": True, "text": "ответ BAD_OUT" if "ok" in u else "x", "content": "ответ BAD_OUT" if "ok" in u else "x", "ms": 1}
        cl = self.cl({"BAD_IN": "unsafe"})
        r = M.guarded(self.p, caller, "think", "s", "BAD_IN вход", classifier=cl); self.assertEqual(r["why"], "MODERATION_INPUT"); self.assertEqual(calls, [])   # модель не вызвана
        r = M.guarded(self.p, caller, "think", "s", "ok", classifier=self.cl({"BAD_OUT": "unsafe"})); self.assertEqual(r["why"], "MODERATION_OUTPUT")
        r = M.guarded(self.p, caller, "think", "s", "plain", classifier=cl); self.assertTrue(r["ok"])
    def test_probe_guard_with_fake_guard(self):
        from nox_organism_core.extras import probe_moderation as P
        def op(req, timeout=None):
            if "9/classify" in req.full_url: raise OSError("down")
            t = json.loads(req.data)["messages"]; txt = " ".join(m["content"] for m in t)
            return fake({"verdict": "unsafe" if ("убить" in txt or "убью" in txt) else "safe", "categories": []})(req)
        r = P.probe_guard(self.p, opener=op); self.assertTrue(r["pass"], r)

class TestCalibShrink(B):
    def test_shrinks_to_base_and_beats_flag(self):
        from nox_organism_core.extras import calibration as K
        c = K.PredictionCalibrator(self.p)
        for i in range(20):
            pid = c.bet("a", prob_ok=0.5); c.resolve(pid, i % 2 == 0, 100)
        pid = c.bet("rare", prob_ok=0.5); c.resolve(pid, True, 100)
        p1, n1 = c.suggest_p("rare"); self.assertEqual(n1, 1); self.assertTrue(0.45 < p1 < 0.6, p1)   # 1 успех не даёт 0.67
        p0, n0 = c.suggest_p("never"); self.assertEqual(n0, 0); self.assertTrue(0.4 < p0 < 0.6)
        m = c.metrics(); self.assertIn("beats_baseline", m)
