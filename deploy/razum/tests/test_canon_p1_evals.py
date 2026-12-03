# -*- coding: utf-8 -*-
"""P1: evals (NX10-B01/B02/B03/B05, подкарточки -01..-03). Синтетика; живая модель — HOLD(K1)."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import evals as E

class T(unittest.TestCase):
    def test_b01(self):
        qs = E.make_b01(); self.assertEqual(len(qs), 60); self.assertEqual(sum(q["abs"] for q in qs), 12)
        run = lambda sc, gc, ab: {q["id"]: {"retrieved_hit": sc, "search_correct": sc, "gold_correct": gc, "abstained": ab} for q in qs}
        r = E.b01_report(qs, run(True, True, True)); self.assertTrue(r["pilot_ok"]); self.assertEqual(r["gap_pp"], 0.0)
        r = E.b01_report(qs, run(False, True, True)); self.assertEqual(r["direction"], "поиск"); self.assertFalse(r["pilot_ok"])   # gold высокий, поиск низкий
        r = E.b01_report(qs, run(False, False, True)); self.assertIn("поиск причину не объясняет", r["direction"])                 # слабы оба
        qs2 = qs + []; qs2[13] = dict(qs2[13], need=6)                                                                              # B01-03: 6 сессий при top-5
        r = E.b01_report(qs2, run(True, True, True)); self.assertIn(qs2[13]["id"], r["unreachable_by_topk"]); self.assertLess(r["ceiling"], 1.0)
        self.assertEqual(E.wilson(0, 0), (0.0, 0.0))
    def test_b02(self):
        js = E.make_journals(); self.assertEqual(len(js), 20); self.assertTrue(all(6 <= sum(1 for t in j["turns"] if t["t"] < 100) <= 8 and len(j["questions"]) == 5 for j in js))
        self.assertEqual({j["lang"] for j in js}, {"ru", "es"})
        r = E.b02_run(js); self.assertEqual(r["n"], 100); self.assertEqual(r["unknown_cases"], 20); self.assertEqual(r["invented_causes"], 0); self.assertTrue(r["pilot_ok"]); self.assertGreaterEqual(r["macro_f1"], 0.85)
        # контрпример: «выдумывающий» классификатор проваливает критерий
        liar = lambda j, q: "CAUSE"; self.assertFalse(E.b02_run(js, liar)["pilot_ok"]); self.assertEqual(E.b02_run(js, liar)["invented_causes"], 20)
        # B02-03: удалить реплику-причину -> порядок остаётся, причина не приписывается
        j = js[0]; q = next(x for x in j["questions"] if x["gold"] == "CAUSE")
        self.assertEqual(E.classify_relation(j, q)[0], "CAUSE"); self.assertEqual(E.classify_relation(E.drop_cause_turn(j, q), q)[0], "ORDER")
        self.assertEqual(E.macro_f1(["CAUSE", "ORDER", "UNKNOWN"], ["CAUSE", "ORDER", "UNKNOWN"]), 1.0)
    def test_b03(self):
        L = E.LENGTHS; good = {f: {4096: .95, 16384: .93, 65536: .9, 131072: .88} for f in E.FAMILIES}
        r = E.effective_length(good); self.assertEqual(r["window"], 131072)
        bad = {f: dict(v) for f, v in good.items()}; bad["var_trace"][65536] = 0.5            # провал на 64K, успех на 128K
        r = E.effective_length(bad); self.assertEqual(r["window"], 16384); self.assertEqual(r["non_continuous_pass"], [131072])
        bad["var_trace"][16384] = 0.7; self.assertEqual(E.effective_length(bad)["window"], 4096); self.assertEqual(E.effective_length(bad)["worst_family"][16384], "var_trace")
        r = E.effective_length(good, truncated={65536: True}); self.assertEqual(r["window"], 16384); self.assertEqual(r["hidden_truncation"], [65536])
        self.assertTrue(E.fits(60000, 65536, 4000)); self.assertFalse(E.fits(63000, 65536, 4000))
    def test_b05(self):
        ds = E.make_dossiers(); self.assertEqual(len(ds), 30); self.assertTrue(all(len(d["required"]) == 5 for d in ds)); self.assertEqual(sum(len(d["required"]) for d in ds), 150)
        d = ds[0]; r = E.b05_score(d["required"], d["text"]); self.assertEqual((r["precision"], r["recall"]), (1.0, 1.0)); self.assertTrue(r["pilot_ok"])
        # B05-03: «5 мг» -> «5 г»
        d2 = {"required": [{"key": "k", "value": "5", "unit": "мг"}], "text": "Доза 5 мг."}; bad = E.b05_score(d2["required"], "Доза 5 г.")
        self.assertTrue(bad["critical_errors"]); self.assertFalse(bad["pilot_ok"]); self.assertEqual(E.b05_score(d2["required"], d2["text"])["critical_errors"], [])
        # короткий ответ с высокой точностью, но без обязательных деталей -> низкая полнота
        short = E.b05_score(d["required"], d["text"].split(". ")[0] + "."); self.assertEqual(short["precision"], 1.0); self.assertLess(short["recall"], .9); self.assertFalse(short["pilot_ok"])
        wrong = E.b05_score(d["required"], d["text"] + " Срок 1999-01-01.")
        self.assertIn("дата: 1999-01-01", wrong["critical_errors"])
if __name__ == "__main__": unittest.main()
