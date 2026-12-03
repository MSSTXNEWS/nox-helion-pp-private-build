# -*- coding: utf-8 -*-
"""P1 канона: reasoning2 (RZN-002/003/004/008/010/011/012/016/021/022). Критерий + контрпроверка на каждый ID."""
import os, sys, unittest
from fractions import Fraction as F
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import reasoning2 as R

class T(unittest.TestCase):
    def test_003(self):
        h = {"H1": {"A": 1, "B": 0}, "H2": {"A": 1, "B": 1}}
        r = R.pick_test(h, {"A": 1, "B": 2}, 2)
        self.assertEqual(r["chosen"], "B"); self.assertEqual(r["expected"], {0: ["H1"], 1: ["H2"]}); self.assertEqual(r["spent"], 2)
        r = R.pick_test(h, {"A": 1, "B": 2}, 1)
        self.assertIsNone(r["chosen"]); self.assertEqual(r["spent"], 0); self.assertEqual(r["open"], ["H1", "H2"]); self.assertIn("неразличимы", r["why"])
    def test_004(self):
        r = R.min_conflicts([("A", ">=", 5), ("B", "<=", 3), ("C", "<=", 10)])
        self.assertEqual(r["conflicts"], [["A", "B"]]); self.assertEqual(r["if_removed"]["A"]["example"], 3); self.assertEqual(r["if_removed"]["B"]["example"], 5)
        r = R.min_conflicts([("A", ">=", 5), ("B", "<=", 5), ("C", "<=", 10)])
        self.assertTrue(r["feasible"]); self.assertEqual(r["conflicts"], []); self.assertEqual(r["example"], 5)
        r = R.min_conflicts([("A", ">", 5), ("B", "<=", 5)]); self.assertEqual(r["conflicts"], [["A", "B"]])   # строгое неравенство
    def test_008(self):
        r = R.duration("2026-10-25T02:30:00+02:00", "2026-10-25T02:30:00+01:00")
        self.assertEqual(r["seconds"], 3600); self.assertEqual(r["utc"], ("00:30", "01:30")); self.assertEqual(r["local"][0][:5], r["local"][1][:5])
        r = R.duration("02:30", "02:30"); self.assertEqual(r["status"], "UNDEFINED"); self.assertIsNone(r["seconds"])
    def test_010(self):
        it = [("1.00", "0.02", "m"), ("50", "1", "cm")]
        r = R.interval_check(it, "1.50", "m"); self.assertEqual(r["interval"], (1.47, 1.53)); self.assertEqual(r["status"], "не определено")
        self.assertEqual(R.interval_check(it, "1.54", "m")["status"], "выполнено")
        self.assertEqual(R.interval_check(it, "1.46", "m")["status"], "нарушено")      # номинал 1,50 интервал не заменяет
    def test_011(self):
        g = {"fast": {"A": (9, 10), "B": (72, 90)}, "slow": {"A": (27, 90), "B": (2, 10)}}
        r = R.standardize(g, {"fast": F(1, 2), "slow": F(1, 2)})
        self.assertEqual((r["raw"]["A"], r["raw"]["B"]), (0.36, 0.74)); self.assertAlmostEqual(r["standardized"]["A"], 0.6); self.assertAlmostEqual(r["standardized"]["B"], 0.5)
        self.assertAlmostEqual(r["std_diff_pp"], 10.0); self.assertTrue(r["reversal"])
        r = R.standardize(g); self.assertIsNone(r["standardized"]); self.assertEqual(r["status"], "условно"); self.assertIn("fast", r["within"])
    def test_012(self):
        exo = {"U": {0: F(1, 2), 1: F(1, 2)}}
        eqs = [("X", lambda e: e["U"]), ("Y", lambda e: e["U"])]
        self.assertEqual(R.scm_query(exo, eqs, ("Y", 1), evidence={"X": 1}), 1)
        self.assertEqual(R.scm_query(exo, eqs, ("Y", 1), do={"X": 1}), F(1, 2))
        m = {"Y=X": (exo, [("X", lambda e: e["U"]), ("Y", lambda e: e["X"])]), "Y=U": (exo, eqs)}
        r = R.do_from_data([(0, 0), (1, 1)], m, 1); self.assertEqual(r["status"], "UNDEFINED"); self.assertEqual(r["answers_by_compatible_model"], {"Y=X": 1, "Y=U": F(1, 2)})
    def test_016(self):
        c = {"A": {"S1": 2, "S2": 9}, "B": {"S1": 5, "S2": 6}}
        r = R.regret_choice(c); self.assertEqual(r["best_by_scenario"], {"S1": 2, "S2": 6}); self.assertEqual(r["regret"]["A"], {"S1": 0, "S2": 3}); self.assertEqual(r["regret"]["B"], {"S1": 3, "S2": 0})
        self.assertEqual(r["chosen"], ["A", "B"]); self.assertTrue(r["tie"])
        c["B"]["S1"] = 4; r = R.regret_choice(c); self.assertEqual(r["score"], {"A": 3, "B": 2}); self.assertEqual(r["chosen"], ["B"])
        self.assertEqual(R.regret_choice(c, "expected")["status"], "UNDEFINED")
    def test_021(self):
        ru = R.remaining_length("Две катушки по 1,5 м и 30 см обрезка; сколько осталось?")
        es = R.remaining_length("Se descartan 0,3 m de dos bobinas de 150 cm cada una")
        self.assertEqual(ru["meters"], F(27, 10)); self.assertEqual(es["meters"], F(27, 10)); self.assertEqual(es["cm"], 270)
        es2 = R.remaining_length("Se descartan 0,03 m de dos bobinas de 150 cm cada una")
        self.assertEqual(es2["meters"], F(297, 100)); self.assertNotEqual(es2["meters"], es["meters"])
    def test_022(self):
        r = R.check_premise(12, 9, 3); self.assertFalse(r["premise_true"]); self.assertEqual(r["correction"], "B на 3 меньше A"); self.assertEqual(r["total"], 21); self.assertIn("неизвестна", r["cause"])
        r = R.check_premise(None, 9, 3); self.assertEqual(r["confirmed"], {"B": 9}); self.assertEqual(r["need"], ["A"]); self.assertIsNone(r["total"])
    def test_002(self):
        r = R.span_roots({"A": "Сборка заняла 42 с.", "B": "По A — 42 с. В нашем повторе — 48 с."})
        b = r["claims"]["B"]; self.assertEqual(b[0]["roots"], ["A"]); self.assertEqual(b[1]["roots"], ["B"])
        self.assertEqual(r["independent_runs"], {"A": [42.0], "B": [48.0]}); self.assertIsNone(r["averaged"])
        r = R.span_roots({"A": "Сборка заняла 42 с.", "B": "По A — 0,7 минуты."})
        self.assertEqual(r["claims"]["B"][0]["roots"], ["A"]); self.assertNotIn("B", r["independent_runs"])
if __name__ == "__main__": unittest.main()
