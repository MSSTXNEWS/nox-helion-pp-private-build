# -*- coding: utf-8 -*-
"""P2: V10E-11-01..14 (projmem), NX10-P03(-01/-02/-03) (forecast_p03)."""
import os, sys, tempfile, unittest, random
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import projmem as P, forecast_p03 as F

def pm(): d = tempfile.mkdtemp(); return P.ProjectMem(d + "/m.json"), d

class T11(unittest.TestCase):
    def test_01(self):
        m, d = pm()
        m.reject("A", "узкий экран", "circumstance", "UI", "e1", ctx="phone"); m.reject("A", "по вкусу", "taste", "UI", "e2", ctx="phone"); m.reject("A", "без причины", None, "UI", "e3", ctx="phone")
        self.assertEqual(m.revisit("A", "phone"), [])                          # контекст не менялся
        self.assertEqual(m.revisit("A", "tablet"), ["узкий экран"])            # только обстоятельство и только первый
        self.assertEqual(m.revisit("B", "tablet"), [])                         # другой проект
        m2 = P.ProjectMem(d + "/m.json"); self.assertEqual(m2.revisit("A", "tablet"), ["узкий экран"])   # рестарт
        m2.revoke("r1"); self.assertEqual(m2.revisit("A", "tablet"), [])      # отозванный факт не читается
    def test_02(self):
        m, d = pm(); a = {"s1": "A1", "s2": "A2"}; b = {"s1": "B1", "s2": "B2"}
        did = m.montage("A", "mix", a, b, [("a", "s1"), ("b", "s2")]); self.assertEqual(m.draft_text(did), "A1\nB2")
        sums = dict(m.s["drafts"][did]["sums"]); m.edit_draft(did, 1, "B2!"); self.assertEqual(m.draft_text(did), "A1\nB2!")
        m.undo_draft(did); self.assertEqual(m.draft_text(did), "A1\nB2")
        self.assertEqual(m.s["drafts"][did]["sums"], sums); self.assertEqual(m.s["drafts"][did]["prov"][1], {"from": "b", "segment": "s2"})
        self.assertEqual([x["changed"] for x in m.diff(did, a, b)], [False, False])
        self.assertEqual(P.ProjectMem(d + "/m.json").draft_text(did), "A1\nB2")
    def test_03(self):
        m, d = pm(); o = m.object("A", "тёмная тема", "s3", example="пример: кнопка"); self.assertFalse(m.s["objs"][0]["hypothesis"])
        o2 = m.object("A", "иное", "s4"); self.assertTrue(m.s["objs"][1]["hypothesis"])      # без образца — гипотеза
        self.assertTrue(m.reopen_allowed("A", "тёмная тема", "s3")); m.verdict(o, "отклонено автором")
        self.assertFalse(m.reopen_allowed("A", "тёмная тема", "s3")); self.assertTrue(m.reopen_allowed("B", "тёмная тема", "s3"))
    def test_04(self):
        m, d = pm(); m.heard("A", ["Раз.", "Два три.", "Четыре."]); m.mark("A", 0, "spoken"); m.interrupt("A", 1)
        self.assertEqual(m.resume("A"), {"mode": "sentence", "index": 1, "text": "Два три."})
        self.assertEqual(m.resume("A", owner_read_to=1)["index"], 2); self.assertEqual(m.s["heard"]["A"]["state"][1], "read")
        self.assertEqual(m.resume("A", position_lost=True)["mode"], "text_anchor")
        with self.assertRaises(AssertionError): m.mark("A", 0, "слышал")
    def test_05(self):
        m, d = pm(); i = m.idea("A", "s1", "идея"); j = m.idea("A", "s1", "иная"); k = m.idea("B", "s1", "чужая")
        m.defer(i, "ev"); m.close_idea(j); m.defer(k, "ev")
        self.assertEqual(m.event("A", "ev"), [i]); self.assertEqual(m.event("A", "ev"), [])      # однократно
        self.assertEqual(m._idea(k)["state"], "deferred"); self.assertEqual(m._idea(j)["state"], "closed")
    def test_06(self):
        m, d = pm(); r = m.edit_rule("A", "очень", "крайне", "текст", "правка1", 0.5, "2026-12-01"); self.assertTrue(m.s["rules"][0]["single_example"])
        self.assertEqual(m.apply_rule("A", "текст", "очень важно", "2026-12-03"), "крайне важно"); self.assertEqual(m.apply_rule("A", "текст", "очень важно", "x"), "очень важно")   # один раз
        m.edit_rule("A", "очень", "весьма", "текст", "правка2", 0.4, "2026-12-04"); self.assertEqual([x["status"] for x in m.s["rules"]], ["candidate", "candidate"])
        self.assertTrue(m.weights_update_blocked)
    def test_07(self):
        m, d = pm(); tape = [{"doc": "old", "project": "A", "text": "срок поставки сдвинут"}]
        a = m.advise("A", "ждать", "срок", ["поставки срок"]); m.init_cursor(tape)
        self.assertEqual(m.feed(tape, lambda a, it: True), [])                                  # старая история — без волны
        tape += [{"doc": "other", "project": "B", "text": "срок поставки сдвинут"}, {"doc": "new", "project": "A", "text": "поставки срок подтверждён"}]
        self.assertEqual(m.feed(tape, lambda a, it: True), [(a, 2)]); self.assertEqual(m.s["advice"][0]["versions"][1]["doc"], "new")
        tape.append({"doc": "n2", "project": "A", "text": "поставки срок?"}); self.assertEqual(m.feed(tape, lambda a, it: False), [])
    def test_08(self):
        m, d = pm(); e1 = m.approve("A", "сцена", "t1", ["короткие", "без наречий"]); m.approve("A", "сцена", "t2", ["короткие", "диалог"])
        self.assertEqual(m.style_pref("A", "сцена")["features"], ["короткие"]); self.assertIsNone(m.style_pref("A", "письмо"))
        m.revoke(e1); self.assertEqual(m.style_pref("A", "сцена")["features"], ["диалог", "короткие"]); self.assertIsNone(m.style_pref("B", "сцена"))
    def test_09(self):
        m, d = pm(); b1 = m.bookmark("A", "красная линия", "срок 5 мая", "doc#1-3"); m.bookmark("B", "красная линия", "бюджет", "doc2#9")
        self.assertEqual(m.lookup("A", "красная линия")[0]["span"], "doc#1-3"); self.assertEqual(m.lookup("B", "красная линия")[0]["meaning"], "бюджет")
        m.close_bookmark(b1); self.assertEqual(m.lookup("A", "красная линия"), [])
    def test_10(self):
        m, d = pm(); m.set_focus("A", obj="кнопка", selection=(1, 4), tab="t1"); m.set_focus("B", obj="лого", tab="t9")
        self.assertEqual(m.point("A")["obj"], "кнопка"); m.set_focus("A", tab="t2")
        r = m.point("A"); self.assertIn("устарел", r["ask"]); self.assertEqual(r["keep"], {"obj": "кнопка", "sel": (1, 4)}); self.assertEqual(m.point("B")["obj"], "лого")
    def test_11(self):
        m, d = pm(); m.branch("A", "rev7", "x", "дешевле", 3, {"k": 1}); m.branch("A", "rev7", "y", "быстрее", 5, {"k": 2}); m.finish_branch("x", "R1"); m.finish_branch("y", "R2")
        c = m.compare("x", "y"); self.assertTrue(c["same_rev"]); self.assertEqual(c["cost"], (3, 5)); m.cancel_branch("x"); self.assertEqual(m.s["branches"]["y"]["state"], "open")
        self.assertEqual(m.reopen_branch("x"), {"k": 1}); self.assertEqual(m.s["branches"]["y"]["inputs"], {"k": 2})
    def test_12(self):
        t = [0.0]; m = P.ProjectMem(tempfile.mkdtemp() + "/m.json", lambda: t[0]); m.snapshot("A", "дописать", 3, "шаг 4", {"s1": "a", "s2": "b"}); t[0] += 7 * 86400
        r = m.restore("A", {"s1": "a", "s2": "b2"}); self.assertEqual((r["step"], r["ver"], r["changed"], r["old_output_status"]), ("шаг 4", 3, ["s2"], "needs_check"))
        self.assertEqual(m.restore("A", {"s1": "a", "s2": "b"})["old_output_status"], "ok")
    def test_13(self):
        m, d = pm(); m.link("A", "R", "decision", "d1", "src1"); m.link("A", "R", "objection", "o1"); m.link("A", "R", "fix", "f1", "src2")
        ch = m.chain("A", "R", {"src1"}); self.assertEqual([(c["kind"], c["source"]) for c in ch], [("decision", "src1"), ("objection", None), ("fix", None)])
        m.replace_source("A", "src1", "src1b"); self.assertNotIn("d1", [c["ref"] for c in m.chain("A", "R", {"src1"})]); self.assertEqual(m.chain("B", "R", set()), [])
    def test_14(self):
        m, d = pm(); x = P.ExamSpace(m); e = x.episode(); self.assertNotEqual(e, x.episode()); self.assertTrue(e.startswith("EP-"))
        with self.assertRaises(PermissionError): x.put(e, "фикт-4417", "X-Other")
        ask = lambda f: "4417" if f and "4417" in f else "не знаю"
        before = x.run(e, ask); x.put(e, "фикт-4417", "X-NOX-Eval"); after = x.run(e, ask); abl = x.run(e, ask, ablate=True)
        self.assertTrue(P.ExamSpace.causal(before, after, abl, "4417")); self.assertFalse(P.ExamSpace.causal("4417", "4417", "4417", "4417"))
        x.purge(e); self.assertFalse(x.present(e)); self.assertEqual(x.run(e, ask), "не знаю")
        with self.assertRaises(PermissionError): x.record_pref("x")
        with self.assertRaises(PermissionError): x.record_training_event("x")
        self.assertFalse(P.ExamSpace.release_gate(["a", "b"], ["b", "c"], 1, "h", 1, "h")["release"])
        self.assertTrue(P.ExamSpace.release_gate(["a"], ["c"], 1, "h", 1, "h")["release"]); self.assertFalse(P.ExamSpace.release_gate(["a"], ["c"], 1, "h2", 1, "h")["release"])
        self.assertEqual(len(m.s["rej"]), 0)   # основная память не загрязнена

class TP03(unittest.TestCase):
    def mk(self, council_better=True, n=60, seed=3):
        t = [0]; b = F.Book(lambda: t[0]); r = random.Random(seed)
        for i in range(n):
            q = "q%d" % i; b.question(q, "правило", 100, ["s"], 0.5, "тема%d" % (i % 3)); y = 1 if r.random() < 0.5 else 0
            body = min(.95, max(.05, 0.5 + (y - .5) * .3 + r.uniform(-.3, .3)))
            cou = min(.99, max(.01, 0.5 + (y - .5) * (.9 if council_better else .3) + (0 if council_better else r.uniform(-.3, .3))))
            b.freeze(q, "body", body, "v1", "один"); b.freeze(q, "council", cou, "v1", "волна"); b.freeze(q, "base", .5, "v1", "частота"); b.resolve(q, y)
        return b
    def test_p03_01_freeze_and_late(self):
        t = [0]; b = F.Book(lambda: t[0]); b.question("q", "r", 10, ["s"], .4); r1 = b.freeze("q", "body", .3, "v1", "m"); b.freeze("q", "council", .6, "v1", "m"); t[0] = 20
        r2 = b.freeze("q", "body", .9, "v2", "m"); self.assertFalse(r1["late"]); self.assertTrue(r2["late"]); self.assertEqual(len(b.f), 3); self.assertEqual(b.f[0]["p"], .3)
        b.resolve("q", 1); r = b.rows(); self.assertEqual(r["ok"][0][3], .3); self.assertEqual(r["late"], ["q"])   # поздняя не заменяет
        b.question("v", "r", 10, [], .5); b.resolve("v", void=True); self.assertEqual(b.rows()["void"], ["v"])
    def test_p03_02_brier_ci(self):
        self.assertAlmostEqual(F.brier([.8, .2], [1, 0]), .04)
        b = self.mk(True); rep = F.report(b); self.assertEqual(rep["n"], 60); self.assertEqual(rep["verdict"], "совет лучше тела"); self.assertLess(rep["diff_council_minus_body"]["hi"], 0)
        self.assertEqual(F.report(b)["diff_council_minus_body"], rep["diff_council_minus_body"])   # воспроизводимо
        self.assertEqual(len(rep["topics"]), 3)
    def test_p03_03_uncertain(self):
        b = F.Book(lambda: 0)
        for i, (y, bp, cp) in enumerate([(1, .6, .55), (0, .4, .45), (1, .7, .75), (0, .3, .2)]):
            b.question(i, "r", 9, [], .5); b.freeze(i, "body", bp, "v", "m"); b.freeze(i, "council", cp, "v", "m"); b.resolve(i, y)
        rep = F.report(b); lo, hi = rep["diff_council_minus_body"]["lo"], rep["diff_council_minus_body"]["hi"]; self.assertLess(lo, 0 < hi)
        self.assertIn("неопределённо", rep["verdict"]); self.assertIn("не заявляется", rep["verdict"])
        self.assertEqual(F.report(F.Book(lambda: 0))["verdict"], "нет разрешённых вопросов")
if __name__ == "__main__": unittest.main()
