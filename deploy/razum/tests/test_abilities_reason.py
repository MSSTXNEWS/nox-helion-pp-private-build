# -*- coding: utf-8 -*-
import os, sys, unittest
from fractions import Fraction as F
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import abilities_reason as R

class T(unittest.TestCase):
    def test_M001(self):
        w = R.WorkMem("q1", "v1"); w.put("площадь", 12, "m2", "длина*ширина")
        g = w.get("площадь"); self.assertEqual((g["value"], g["unit"], g["src"], g["status"]), (12, "m2", "длина*ширина", "ok"))
        self.assertEqual(w.set_input("v2"), ["площадь"]); self.assertEqual(w.get("площадь")["status"], "stale")   # контр: устаревший вывод не остаётся
    def test_M002_M009_M007(self):
        g = R.StepGraph(); [g.fact(x) for x in ("a", "b")]
        g.step("s1", ["a"]); g.step("s2", ["s1"]); g.step("t1", ["b"]); g.step("final", ["s2", "t1"])
        r = g.change("a"); self.assertEqual(r["recompute"], ["final", "s1", "s2"]); self.assertIn("t1", r["kept"])
        g2 = R.StepGraph(); g2.fact("a"); g2.fact("b"); g2.step("s1", ["a"]); g2.step("t1", ["b"])
        r = g2.retract("a"); self.assertEqual(r["recompute"], ["s1"]); self.assertEqual(r["facts"], ["b"])
        g3 = R.StepGraph(); g3.step("r1", []); g3.step("r2", []); g3.step("cmp", ["r1", "r2"])
        self.assertEqual(g3.levels(), [["r1", "r2"], ["cmp"]])
        g3.step("r1", ["cmp"]); 
        with self.assertRaises(ValueError): g3.levels()
    def test_M011_M003(self):
        r = R.check_equality("18 × 7 = 116"); self.assertFalse(r["ok"]); self.assertEqual(r["recomputed"], 126)
        self.assertTrue(R.check_equality("18 × 7 = 126")["ok"])
        self.assertEqual(R.first_wrong_step(["2+3=5", "5*4=21", "21-1=20"])["index"], 1)    # итог верен, шаг нет
        self.assertIsNone(R.first_wrong_step(["2+3=5", "5*4=20"])["index"])
        with self.assertRaises(ValueError): R.calc("__import__('os')")
    def test_M012(self):
        self.assertEqual(R.qsum([(1, "m"), (50, "cm")], "m"), F(3, 2))
        with self.assertRaises(R.DimensionError): R.qsum([(1, "m"), (2, "s")], "m")
    def test_M015(self):
        self.assertEqual(R.fallacy_check({"claim": "cause", "evidence": [{"kind": "temporal"}]})["fallacy"], "post hoc")
        self.assertIsNone(R.fallacy_check({"claim": "cause", "evidence": [{"kind": "temporal"}, {"kind": "mechanism"}]})["fallacy"])
    def test_M016(self):
        r = R.date_conflicts([("before", "fri"), ("only", "sat")]); self.assertFalse(r["feasible"]); self.assertEqual(len(r["conflicts"]), 1)
        r = R.date_conflicts([("before", "fri"), ("not", "mon")]); self.assertTrue(r["feasible"]); self.assertEqual(r["days"], ["tue", "wed", "thu"])
    def test_M017(self):
        st = [("a", lambda: (1, 5)), ("b", lambda: (2, 5)), ("c", lambda: (3, 5))]
        r = R.run_budget(st, 8); self.assertEqual((r["status"], r["last_completed"], r["spent"], r["skipped"]), ("budget_exhausted", "b", 10, ["c"]))
        self.assertEqual(r["done"], {"a": 1, "b": 2})
        self.assertEqual(R.run_budget(st, 100)["status"], "complete")
    def test_M019(self):
        self.assertTrue(R.early_exit(True, True)["exit"]); self.assertFalse(R.early_exit(True, True, True)["exit"]); self.assertFalse(R.early_exit(True, False)["exit"])
    def test_M022(self):
        d = R.LoopDetector(); out = [d.step("grep", ["x"]) for _ in range(4)]
        self.assertFalse(out[0]["loop"]); self.assertEqual(out[2]["next"], "change_method"); self.assertEqual(out[3]["next"], "stop")
        d = R.LoopDetector(); self.assertFalse(any(d.step("grep", [i])["loop"] for i in range(5)))   # новые данные -> не цикл
    def test_M024(self):
        a = R.Assumptions(); a.assume("A"); a.assume("B"); a.conclude("C1", ["A"]); a.conclude("C2", ["B"])
        self.assertEqual(a.count(), 2); r = a.drop("A"); self.assertEqual((r["count"], r["affected"]), (1, ["C1"]))
    def test_M025(self):
        r = R.question_drift("Какой срок поставки?", "Цена 500 EUR"); self.assertFalse(r["ok"]); self.assertEqual(r["asked"], "срок")
        self.assertTrue(R.question_drift("Какой срок поставки?", "Срок 5 дней")["ok"])
    def test_M029(self):
        o = [{"name": "A", "cost": 120, "q": 9}, {"name": "B", "cost": 90, "q": 7}]
        r = R.constrained_pick(o, {"cost": 100}, "q"); self.assertEqual(r["chosen"]["name"], "B"); self.assertEqual(r["excluded"][0][0], "A")
    def test_M039(self):
        r = R.atomize("Версия 2.1 вышла 3 мая и поддерживает 12 языков", {"Версия 2.1 вышла 3 мая"})
        self.assertEqual([x["status"] for x in r], ["accepted", "open"])
    def test_M041_M042(self):
        c = R.Chain(["verifier", "schema"]); c.report("schema", True)
        s = c.status(); self.assertEqual(s["links"]["verifier"], "unknown"); self.assertFalse(s["full_success"])
        c.report("verifier", True); self.assertTrue(c.status()["full_success"])
        f = R.conservative_final([{"t": "x", "verified": True}], verifier_up=False)[0]; self.assertFalse(f["verified"]); self.assertIn("НЕ ПРОВЕРЕНО", f["mark"])
if __name__ == "__main__": unittest.main()
