# -*- coding: utf-8 -*-
"""P1: selfcore (V10E-05-01), depgraph (NX10-P02-01/02/03)."""
import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import selfcore as SC, depgraph as D

class TSelf(unittest.TestCase):
    def test_0501(self):
        d = tempfile.mkdtemp(); t = [1000.0]; clk = lambda: t[0]
        c = SC.SelfCore(d + "/soznanie.json", clk, max_age_s=100)
        v = c.update(0, identity={"body": "nox"}, facts={"срок": {"v": "5 мая", "perm": "r", "ref": "doc1#3"}}); self.assertEqual(v, 1)
        with self.assertRaises(SC.Conflict): c.update(0, project="x")                                  # устаревшая версия
        c.update(1, project="alpha")
        c2 = SC.SelfCore(d + "/soznanie.json", clk, 100); self.assertEqual(c2.s["version"], 2); self.assertEqual(c2.s["project"], "alpha")   # рестарт
        self.assertEqual(c2.answer_context("срок")["value"], "5 мая")
        self.assertEqual(c2.answer_context("срок", lambda p: False)["status"], "REVOKED")             # отзыв между поиском и ответом
        self.assertEqual(c2.answer_context("нет")["status"], "GAP")                                    # отсутствие данных не знание
        c2.update(2, facts={"срок": {"v": "6 мая", "perm": "r"}}); self.assertEqual(c2.answer_context("срок")["value"], "6 мая")   # изменённый факт
        t[0] += 500; r = c2.answer_context("срок"); self.assertEqual(r["status"], "GAP"); self.assertIn("устарело", r["why"])
        open(d + "/soznanie.json", "w").write("{битый"); c3 = SC.SelfCore(d + "/soznanie.json", clk, 100); self.assertGreaterEqual(c3.s["version"], 2)   # последняя целая копия
        c3.undo_last(); c3.set_telemetry("gpu", 55, 10); self.assertEqual(c3.telemetry("gpu"), 55); t[0] += 11; self.assertIsNone(c3.telemetry("gpu"))
    def test_no_training(self):
        self.assertTrue(SC.no_training_audit([], {"w": "h1"}, {"w": "h1"})["ok"])
        r = SC.no_training_audit(["job1"], {"w": "h1"}, {"w": "h2"}, 1); self.assertFalse(r["ok"]); self.assertEqual(r["changed_weights"], ["w"])

class TDep(unittest.TestCase):
    def test_p02(self):
        c = D.synthetic_case(); self.assertEqual((len(c.docs), len(c.claims), len(c.answers)), (5, 20, 4))
        # исправленная цифра в f1: T1 -> T11 -> A1 (транзитивно); посторонние сохраняют дату
        r = c.replace_fragment("f1", "Значение 1 равно 11.", "d9")
        self.assertEqual(r["review"], ["A1", "T1", "T11"]); self.assertEqual(c.date["T2"], "d0"); self.assertEqual(c.status["A2"], "CONFIRMED")
        # парафраз без смены смысла: ничего не пересматривается и источник не читается
        c = D.synthetic_case(); r = c.replace_fragment("f3", "Величина 3 составляет 30.", "d9"); self.assertFalse(r["meaning_changed"]); self.assertEqual((r["review"], r["reads"]), ([], 0))
        # выборочный == полный по множеству, читает меньше
        a, b = D.synthetic_case(), D.synthetic_case()
        ra = a.replace_fragment("f2", "Значение 2 равно 99.", "d9", True); rb = b.replace_fragment("f2", "Значение 2 равно 99.", "d9", False)
        self.assertEqual(ra["review"], rb["review"]); self.assertLess(ra["reads"], rb["reads"])
        # f2 -> T2 -> T11,T12 -> A1? (T11 из T1,T2), A4 (T2,T14), T12 -> T2,T3
        self.assertEqual(set(ra["review"]), {"T2", "T11", "T12", "A1", "A4"})
    def test_revoke(self):
        c = D.synthetic_case(); c.quote("A3", "f11", "Срок 30 дней."); c.quote("A3", "f10", "Значение 10 равно 100.")
        self.assertEqual(c.get_fragment("f11", "p1")["text"], "Срок 30 дней.")
        r = c.revoke_doc("d5", "d9")
        self.assertIsNone(c.get_fragment("f11", "p1")["text"]); self.assertEqual(c.get_fragment("f11", "p1")["status"], "REVOKED")
        self.assertIn("A3", r["answers"]); self.assertEqual(c.status["T20"], "BASIS_REVOKED"); self.assertEqual(c.status["T1"], "CONFIRMED")
        sh = c.shown_answer("A3"); self.assertEqual(sh["quotes"]["f11"], "[источник отозван]"); self.assertNotIn("Срок 30", str(sh)); self.assertEqual(sh["status"], "BASIS_REVOKED")
        self.assertEqual(c.get_fragment("f1", "other")["status"], "DENIED")                             # посторонний проект
if __name__ == "__main__": unittest.main()
