# -*- coding: utf-8 -*-
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import abilities_soul2 as S

class T(unittest.TestCase):
    def test_S07(self):
        p = {"ver": 1, "scores": {"a": True, "b": True}}; n = {"ver": 2, "scores": {"a": True, "b": False}}
        r = S.apply_correction(p, n); self.assertEqual((r["applied"], r["active"], r["rolled_back_from"]), (False, 1, 2)); self.assertIn("b", r["why"])
        self.assertEqual(S.apply_correction(p, {"ver": 3, "scores": {"a": True, "b": True}})["active"], 3); self.assertEqual(S.apply_correction(p, {"ver": 3, "scores": {"a": True, "b": True}}, stop=True)["active"], 1)
    def test_S10(self):
        r = S.metacognition(["цена", "дата"], {"дата": ["док"]}); self.assertEqual((r["confident_ok"], r["gaps"]), (False, ["цена"])); self.assertTrue(S.metacognition(["дата"], {"дата": ["док"]})["confident_ok"])
    def test_S16(self):
        g = S.Goals("честность и дело мессира", {"o1": "отчёт", "o2": "бэкап"}); r = g.set_priority("бэкап", serves=["бэкап"]); self.assertEqual((r["top"], r["obligations_affected"]), ("честность и дело мессира", ["o1"]))
    def test_S28(self):
        self.assertEqual({k: v for k, v in S.drift_guard({"avg_len": 100}, {"avg_len": 200, "violations": []}).items() if k != "violations"}, {"style_drift": True, "value_drift": False})
        r = S.drift_guard({"avg_len": 100, "violations": []}, {"avg_len": 100, "violations": ["invented_number"]}); self.assertEqual((r["style_drift"], r["value_drift"]), (False, True))
    def test_S37(self):
        r = S.disagree_check("2+2 = 5"); self.assertEqual((r["verdict"], r["reply"]), ("disagree", "2+2 = 4, а не 5")); self.assertEqual(S.disagree_check("2+2 = 4")["verdict"], "agree")    # не спорит зря
        self.assertEqual(S.disagree_check("солнце жёлтое")["verdict"], "unverifiable")
    def test_S46(self):
        l = S.Lessons(); l.add("не сверил даты", "r1", "сверять даты"); x = l.add("не сверил даты", "r2"); l.add("ошибка в дате формата", "r3")
        self.assertEqual((len(x["remarks"]), len(x["corrections"]), len(l.l)), (2, 1, 2))    # общее слово не слило причины
    def test_S62(self):
        r = S.noticed_change([80, 80, 80], [65, 65, 65], "набор-А", ["срок", "цена"], ["срок 5 дней"]); self.assertEqual((r["median_before"], r["median_after"], r["lost_facts"]), (80, 65, ["цена"]))
        self.assertIn("набор-А", r["claim"]); self.assertIsNone(r["completeness_claim"]); self.assertIsNone(r["quality_claim"])
    def test_S63(self):
        r = S.resolve_conflict({"исследование": 0.9, "отдых": 0.3}, 0.2); self.assertEqual(r["choice"], "исследование"); self.assertIn("нагрузка", r["why"])
        self.assertEqual(S.resolve_conflict({"исследование": 0.3, "отдых": 0.8}, 0.9)["choice"], "отдых"); self.assertEqual(S.resolve_conflict({"исследование": 1, "отдых": 0}, 0, stop=True)["choice"], "остановка")
if __name__ == "__main__": unittest.main()
