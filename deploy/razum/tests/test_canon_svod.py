# -*- coding: utf-8 -*-
"""Канон v10: NX10-SVD-01/02/03 и контрпроверка NX10-RZN-001 (E<->F). Синтетические ответы/«классификатор», веса не нужны."""
import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ["NOX_ROOT"] = tempfile.mkdtemp()
import svod, svod_nli as N, provenance as P

CONTRA = {0: "contradiction", 1: "neutral", 2: "entailment"}
def scorer_factory(calls, contra_pairs=(), boom_on=None, nan=False):
    def sc(a, b):
        calls.append((a, b))
        if boom_on is not None and len(calls) == boom_on: raise RuntimeError("second pair")
        if nan: return [float("nan"), .5, .5]
        return [.95, .03, .02] if (a, b) in contra_pairs else [.05, .15, .8]
    return sc

class SVD01(unittest.TestCase):
    def test_int_and_str_keys_both_directions(self):
        for lab in (CONTRA, {"0": "CONTRADICTION", "1": "Neutral", "2": "Entailment"}):
            c = []; pen, tag, n = N.nli_penalties(["a", "b"], ["27", "99"], scorer_factory(c, {("27", "99")}), lab)
            self.assertEqual(tag, "nli"); self.assertEqual(n, 2)                   # оба направления
            self.assertEqual(pen, [1, 0])
    def test_unknown_labels_hold(self):
        c = []; pen, tag, n = N.nli_penalties(["a", "b"], ["x", "y"], scorer_factory(c), {0: "LABEL_0", 1: "LABEL_1", 2: "LABEL_2"})
        self.assertTrue(tag.startswith("HOLD")); self.assertEqual(pen, [0, 0]); self.assertEqual(c, [])   # даже не зовём классификатор
        self.assertTrue(N.normalize_id2label({0: "contradiction", 1: "contradiction", 2: "entailment"})[0] is None)
    def test_exception_and_nan_leave_no_partial_penalty(self):
        c = []; pen, tag, _ = N.nli_penalties(["a", "b", "c"], ["27", "99", "5"], scorer_factory(c, {("27", "99"), ("27", "5")}, boom_on=3), CONTRA)
        self.assertEqual(pen, [0, 0, 0]); self.assertIn("HOLD:nli-error", tag)       # первая пара уже дала бы штраф
        pen, tag, _ = N.nli_penalties(["a", "b"], ["27", "99"], scorer_factory([], nan=True), CONTRA)
        self.assertEqual(pen, [0, 0]); self.assertIn("HOLD", tag)

class SVD02(unittest.TestCase):
    def test_verbatim_copy_two_calls_three_names(self):
        c = []; names = ["s1", "s2", "s3"]; texts = ["27", "27", "99"]
        pen, tag, n = N.nli_penalties(names, texts, scorer_factory(c, {("27", "99")}), CONTRA)
        self.assertEqual(n, 2); self.assertEqual(pen, [1, 1, 0])                    # копия получила штраф группы; 99 не тронут копией
        g = N.group_verbatim(names, texts); self.assertEqual([x["names"] for x in g], [["s1", "s2"], ["s3"]])
    def test_copy_does_not_change_other_penalty(self):
        base, _, _ = N.nli_penalties(["a", "c"], ["27", "99"], scorer_factory([], {("99", "27")}), CONTRA)
        withcopy, _, _ = N.nli_penalties(["a", "b", "c"], ["27", "27", "99"], scorer_factory([], {("99", "27")}), CONTRA)
        self.assertEqual(base[1], withcopy[2])
    def test_units_and_negation_not_merged(self):
        self.assertTrue(N.materially_different("Масса 27 кг", "Масса 27 г"))
        self.assertFalse(N.materially_different("Масса 27 кг", "Масса составляет 27 кг"))
        for a, b in (("Эта мера безопасна.", "Эта мера не безопасна."), ("El plan es seguro.", "El plan no es seguro."), ("The plan is safe.", "The plan is not safe.")):
            self.assertTrue(N.materially_different(a, b), (a, b))
        self.assertFalse(N.materially_different("не знаю и не скажу", "не помню и не скажу"))   # чётное число отрицаний
    def test_both_dedup_paths_keep_variants(self):
        c = ["Масса груза 27 кг по накладной.", "Масса груза 27 г по накладной.", "Масса груза 27 кг по накладной."]
        old = svod._embed
        try:
            svod._embed = lambda t: None                                                    # путь Jaccard
            keep, tag = svod.stage_dedup(c); self.assertEqual(keep, [0, 1]); self.assertIn("jaccard", tag)
            svod._embed = lambda t: ([[1, 0]] * len(t), "fake")                             # путь embed: косинус=1
            keep, tag = svod.stage_dedup(c); self.assertEqual(keep, [0, 1])
        finally: svod._embed = old

def run_svod(cands, ask, nli_ok=True, ctx=None):
    sv = {k: getattr(svod, k) for k in ("ask", "_embed", "_nli_entail", "stage_rank", "stage_nli", "stage_moa", "stage_fuse")}
    try:
        svod.ask = ask; svod._embed = lambda t: None; svod._nli_entail = lambda p: None
        svod.stage_rank = lambda q, t: ([1.0 - .01 * i for i in range(len(t))], "fake")
        svod.stage_moa = lambda q, p: (None, "HOLD"); svod.stage_fuse = lambda q, p: (None, "HOLD")
        if nli_ok:
            svod.stage_nli = lambda texts, names=None: N.nli_penalties(names, texts, scorer_factory([], {("27", "99")}), CONTRA)[:2]
        else:
            svod.stage_nli = lambda texts, names=None: ([0] * len(texts), "HOLD:no-nli-role")
        if ctx: os.environ["NOX_SVOD_CTX_CHARS"] = str(ctx)
        return svod.svod("сколько?", cands)
    finally:
        for k, v in sv.items(): setattr(svod, k, v)
        os.environ.pop("NOX_SVOD_CTX_CHARS", None)

class SVD03(unittest.TestCase):
    C = {"a1": "Итого 27 единиц.", "a2": "Всего 27 единиц, как сказано.", "a3": "Получается 27 единиц.", "a4": "Сумма — 27 единиц.", "a5": "Сумма равна 99 единиц."}
    def test_fifth_objection_reaches_body(self):
        for nli_ok in (True, False):
            cap = {}
            r = run_svod(self.C, lambda port, msgs, **k: cap.setdefault("p", msgs[-1]["content"]) and "итог", nli_ok=nli_ok)
            self.assertIn("27", cap["p"]); self.assertIn("99", cap["p"]); self.assertIn("a5", r["stages"]["body_input"])
    def test_fifth_survives_tiny_budget(self):
        cap = {}
        r = run_svod(self.C, lambda port, msgs, **k: cap.setdefault("p", msgs[-1]["content"]) and "x", ctx=120)
        self.assertIn("99", cap["p"])
    def test_body_down_unresolved(self):
        r = run_svod(self.C, lambda *a, **k: None)
        self.assertEqual(r["stages"]["final"], "HOLD:body-down->unresolved")
        self.assertIn("НЕ установлено", r["final"]); self.assertIn("27", r["final"]); self.assertIn("99", r["final"])
        self.assertNotIn("закрыт", r["final"])                                              # спорное не объявлено закрытым фактом
    def test_body_down_without_dissent_falls_to_best(self):
        r = run_svod({"a": "Всего 27 единиц.", "b": "Итого 27 единиц."}, lambda *a, **k: None)
        self.assertEqual(r["stages"]["final"], "HOLD:body-down->best-of")

class RZN001Cycle(unittest.TestCase):
    def test_mutual_citation_zero_roots(self):
        E = "Согласно F, тираж составил 500 экземпляров."
        F = "По данным E, тираж составил 500 экземпляров."
        r = P.analyze(["E", "F"], [E, F])
        k = r["clusters"][0]; self.assertEqual(k["n_roots"], 0); self.assertEqual(k["status"], "происхождение не установлено")
        c = r["claims"][0]; self.assertEqual(c["n_independent"], 0); self.assertFalse(c["closed"]); self.assertIn("происхождение не установлено", c["verdict"])
    def test_canon_roots_count_shown(self):
        A = "Документ A сообщает: население города составляет 42 тысячи человек."
        B = "По данным документа A, население города составляет 42 тысячи человек."
        C = "Translation of B: according to B, the city population is 42 thousand people."
        D = "Перепись, проведённая отдельно, подтверждает: в городе живут 42 тысячи жителей."
        r = P.analyze(list("ABCD"), [A, B, C, D])
        self.assertEqual(sorted(sum(([k["origin"]] for k in r["clusters"]), [])), ["A", "D"]); self.assertTrue(all(k["n_roots"] == 1 for k in r["clusters"]))

if __name__ == "__main__": unittest.main()
