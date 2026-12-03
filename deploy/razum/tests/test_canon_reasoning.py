# -*- coding: utf-8 -*-
"""Канон v10: критерии закрытия + контрпроверки для reasoning.py (RZN-007/009/013/014/015/019/005/006). Веса не нужны."""
import os, sys, unittest
from fractions import Fraction as F
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import reasoning as R

ED = [{"id": "A", "label": "10", "effective_from": "2026-02-01T00:00:00Z", "recorded_at": "2026-01-15T00:00:00Z"},
      {"id": "B", "label": "12", "effective_from": "2026-02-05T00:00:00Z", "recorded_at": "2026-02-08T00:00:00Z"}]

class T(unittest.TestCase):
    def test_007(self):
        g = lambda a, k: R.pick_edition(ED, a, k)
        self.assertEqual(g("2026-02-05T00:00:00Z", "2026-02-07T00:00:00Z")["used"]["id"], "A")
        self.assertEqual(g("2026-02-05T00:00:00Z", "2026-02-08T00:00:00Z")["used"]["id"], "B")   # граница включительна
        r = g("2026-02-04T00:00:00Z", "2026-02-09T00:00:00Z"); self.assertEqual(r["used"]["id"], "A")
        r = g("2026-02-05T12:00:00Z", "2026-02-07T00:00:00Z")          # контрпроверка: будущая регистрация скрыта и названа
        self.assertEqual(r["hidden_future_registered"], ["B"]); self.assertIn("A", r["why"])
        self.assertIsNone(g("2026-01-01", "2026-01-02")["used"])

    def test_014(self):
        r = R.enough_parts([8, 9], 7)
        self.assertFalse(r["ask"]); self.assertEqual(r["questions"], 0); self.assertEqual(r["decision"], "да")
        self.assertEqual([r["per_value"][8][1], r["per_value"][9][1]], [1, 2])
        r = R.enough_parts([8, 9], 9)                                   # контрпроверка: ветви + один вопрос
        self.assertTrue(r["ask"]); self.assertEqual(r["questions"], 1)
        self.assertEqual(r["branches"][8][0], "нет"); self.assertEqual(r["branches"][9][0], "да")

    def test_009(self):
        r = R.pool_rates([{"name": "утро", "successes": 1, "trials": 2}, {"name": "вечер", "successes": 9, "trials": 10}])
        self.assertEqual(r["fraction"], F(5, 6)); self.assertEqual(r["percent"], 83.33); self.assertIn("10/12 = 5/6", r["formula"])
        self.assertEqual(r["naive_mean_of_percents_NOT_used"], 70.0); self.assertNotEqual(r["percent"], 70)
        r = R.pool_rates([{"name": "утро", "rate": 50}, {"name": "вечер", "rate": 90}])
        self.assertEqual(r["status"], "UNDEFINED"); self.assertIsNone(r["value"]); self.assertEqual(r["missing_denominators"], ["утро", "вечер"])

    def test_013(self):
        cl = [{"slot": "дата", "source": "A", "value": "4 мая", "primary": 1}, {"slot": "дата", "source": "B", "value": "4 мая", "primary": 1},
              {"slot": "кол", "source": "A", "value": 7, "primary": 1}, {"slot": "кол", "source": "B", "value": 9, "primary": 1}]
        r = R.reconcile(cl)
        self.assertEqual(r["дата"]["status"], "CONFIRMED"); self.assertEqual(r["дата"]["final"], "4 мая")
        self.assertEqual(r["кол"]["status"], "CONTRADICTED"); self.assertEqual(r["кол"]["pairs"], [("A", 7), ("B", 9)]); self.assertIsNone(r["кол"]["final"])
        r = R.reconcile(cl[:2], expected_slots=["дата", "кол"])         # контрпроверка: числа убраны -> MISSING, дата прежняя
        self.assertEqual(r["кол"]["status"], "MISSING"); self.assertEqual(r["дата"]["final"], "4 мая")

    def test_019(self):
        r = R.pp_vs_percent(40, 50)
        self.assertEqual(r["pp"], 10); self.assertEqual(r["relative"], 25); self.assertIn("+10 процентных пунктов", r["pp_text"]); self.assertIn("+25% относительно исходных 40%", r["relative_text"])
        self.assertTrue(r["formula_pp"] and r["formula_rel"])
        r = R.pp_vs_percent(0, 5)
        self.assertEqual(r["pp"], 5); self.assertIsNone(r["relative"]); self.assertIn("не определено", r["relative_text"])

    def test_015(self):
        d, deps = {"A": 4, "B": 3, "C": 2}, [("A", "C"), ("B", "C")]
        r = R.schedule(d, deps, 1); self.assertEqual((r["makespan"], r["starts"]["C"]), (9, 7)); self.assertEqual(r["extra_minutes"], 3)
        r = R.schedule(d, deps, 2); self.assertEqual((r["makespan"], r["starts"]["C"]), (6, 4))
        r = R.schedule(d, deps + [("C", "A")], 2)                       # контрпроверка: цикл -> ни срока, ни плана
        self.assertEqual(r["status"], "CYCLE"); self.assertIsNone(r["makespan"]); self.assertIsNone(r["plan"]); self.assertEqual(r["cycle"], ["A", "C", "A"])

    def test_005_006(self):
        e = R.Evidence("1/4"); e.add("E1", 3); e.add("E2", 3, retells="E1")
        self.assertEqual(e.probability(), F(1, 2))
        e.add("E3", 3); self.assertEqual(e.probability(), F(3, 4)); self.assertEqual(len(e.status()["nonzero_contributions"]), 2)
        before = e.probability(); self.assertTrue(e.revoke("E1"))
        self.assertEqual(e.probability(), F(1, 2))                       # на нынешнюю дату по E3
        self.assertEqual([h["p"] for h in e.history if h["why"] == "add E3"], [before])   # прежняя оценка сохранена как история
        n = len(e.history); self.assertFalse(e.revoke("E1")); self.assertEqual(len(e.history), n); self.assertEqual(e.probability(), F(1, 2))
        e = R.Evidence("1/4"); e.add("E1", 3); e.add("E2", 3, retells="E1"); e.add("E3", 3)
        e.revoke("E2"); self.assertEqual(e.probability(), F(3, 4)); self.assertFalse(e.items["E1"]["revoked"])   # отозван только пересказ
        e = R.Evidence("1/4"); e.add("E1", None)                          # неизвестный LR
        self.assertIsNone(e.probability()); self.assertEqual(e.status()["qualitative_only"], ["E1"])

if __name__ == "__main__": unittest.main()
