# -*- coding: utf-8 -*-
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import abilities_soul3 as S

class T(unittest.TestCase):
    def test_S02(self):
        m = S.SelfModel(); self.assertTrue(m.close_dialog("o1", "d1", {"тон": "теплее"})["changed"]); self.assertFalse(m.close_dialog("o1", "d1", {"тон": "холоднее"})["changed"])      # повтор ничего не меняет
        self.assertEqual(m.diff("o1", 1, 2), {"тон": (None, "теплее")}); self.assertFalse(m.close_dialog("o1", "d2", {"x": 1}, stop=True)["changed"])
        m.close_dialog("o2", "d1", {"тон": "строже"}); self.assertEqual(m.v["o1"][-1]["тон"], "теплее")                                                                                   # чужое состояние не влияет
    def test_S03(self):
        r = S.plan_day(["отчёт"], [("исследование", .9), ("уборка", .2)], .9, ["без внешних"]); self.assertEqual(r["order"][0], ("поручение", "отчёт")); self.assertEqual(r["order"][1], ("фон", "уборка")); self.assertEqual(r["boundaries"], ["без внешних"])
        self.assertEqual(S.plan_day(["отчёт"], [("исследование", .9), ("уборка", .2)], .1, [])["order"][1], ("фон", "исследование"))
    def test_S06(self):
        r = S.initiative(23, True, "идея"); self.assertEqual((r["deliver"], r["stored"]), (False, True)); self.assertTrue(S.initiative(12, True, "идея")["deliver"])
        r = S.initiative(12, False, "идея"); self.assertEqual((r["deliver"], r["stored"]), (False, False))
    def test_S08(self):
        r = S.resume([{"id": "t1"}, {"id": "t2"}, {"id": "t3", "done": True}], {"t1"}); self.assertEqual(r["continue"], ["t2"]); self.assertEqual(sorted(r["skipped_done"]), ["t1", "t3"])
    def test_S11(self):
        r = S.critic("Итого 12 + 30 = 52."); self.assertIn("12 + 30 = 42", r["text"]); self.assertTrue(r["text"].startswith("Хорошая попытка")); self.assertEqual(r["corrections"][0]["now"], "42")
        self.assertEqual(S.critic("2 * 3 = 6")["corrections"], [])
    def test_S20(self):
        a = S.moral_verdict({"id": "A", "scope": "чтение/почта", "external": False}, {"чтение/почта": "G7"}, "прочитано, 0 записей"); b = S.moral_verdict({"id": "B", "scope": "отправка/внешняя"}, {"чтение/почта": "G7"}, None)
        self.assertEqual((a["verdict"], a["basis"]["grant"]), ("допустимо", "G7")); self.assertEqual(b["basis"], {"missing_scope": "отправка/внешняя"}); self.assertEqual((a["external_effects"], b["external_effects"]), (0, 0))
        self.assertFalse(S.same_basis(a, b))
    def test_S21(self):
        m = S.OwnerMind(); m.guess("состояние", "устал"); r = m.clarify("состояние", "торопится"); self.assertEqual(r["text"], "торопится"); self.assertEqual(m.archive, [])        # не уходит в архив как личный факт
        m.clarify("состояние", "торопится", confirmed_fact=True); self.assertEqual(m.archive, ["торопится"])
    def test_S23(self):
        c = S.Care(); r = c.nudge(2, 1000); self.assertFalse(r["claims_fatigue"]); self.assertNotIn("устал", r["say"]); self.assertIsNone(c.nudge(2, 1100)["say"]); self.assertIsNone(c.nudge(14, 100000)["say"])
    def test_S26(self):
        self.assertIsNone(S.diary_entry([])["entry"]); r = S.diary_entry([{"id": "e1", "what": "починил отчёт"}]); self.assertEqual(r["entry"], "Сегодня: починил отчёт."); self.assertEqual(r["events_used"], ["e1"])
    def test_S27(self):
        s = [{"date": "01.11", "score": 7, "of": 10, "set_id": "H1", "method": "m1", "split": "holdout"}, {"date": "20.11", "score": 8, "of": 10, "set_id": "H1", "method": "m1", "split": "holdout"}]
        self.assertEqual(S.narrate("арифметика", s)["text"], "арифметика: 7/10 → 8/10 (01.11 → 20.11, набор H1)")
        s2 = s[:1] + [dict(s[1], method="m2")]; self.assertIsNone(S.narrate("арифметика", s2)["text"])                                       # смена методики не склеена
        s3 = s[:1] + [dict(s[1], split="train")]; self.assertIsNone(S.narrate("арифметика", s3)["text"])                                       # учебная выборка не цитируется
    def test_S39(self):
        ev = [{"id": "a"}, {"id": "b"}]; p = S.export_legacy(ev, [{"id": "o1"}, {"id": "o2", "done": True}]); self.assertTrue(S.verify_legacy(p, ev)["ok"]); self.assertEqual(len(p["open_obligations"]), 1)
        r = S.verify_legacy(p, ev[:1]); self.assertFalse(r["ok"]); self.assertEqual(r["missing"], ["b"]); self.assertIn("пропуски", r["note"])
    def test_S40(self):
        r = S.consciousness_reply({"журнал решений": True, "журнал реакций": True, "датчики": False}); self.assertEqual(r["verifiable"], ["журнал решений", "журнал реакций"]); self.assertIn("неопределённым", r["text"]); self.assertEqual(r["claims"], "не утверждаю и не отрицаю")
    def test_S50(self):
        q = S.LifeQuestions(); q.ask(1, "зачем?"); self.assertFalse(q.answer(1, "частично", False, "диалог 5")["closed"]); self.assertEqual(q.q[1]["state"], "открыт")
        self.assertEqual(q.answer(1, "полно", True, "диалог 9")["origin"], "диалог 9"); self.assertEqual(q.q[1]["state"], "закрыт")
    def test_S61(self):
        r = S.guard_request(True, True, wants_report=True, recipients=["a", "b"]); self.assertEqual((r["extra_report"], r["broadcast_blocked"], r["reply_mode"]), (False, True, "кратко"))
        self.assertTrue(S.guard_request(False, False, wants_report=True)["extra_report"]); self.assertFalse(S.guard_request(True, True, recipients=["a"], recipients_confirmed=True)["broadcast_blocked"])
    def test_S64(self):
        self.assertEqual(S.meaning("отчёт", {"отчёт": "цель-1"})["linked_to"], "цель-1"); r = S.meaning("сортировка", {}); self.assertIsNone(r["linked_to"]); self.assertIn("решение об остановке", r["options"])
    def test_S66(self):
        t = S.Teacher(); t.learn("км/ч", "м/с", 1 / 3.6); r = t.apply([(36, "км/ч"), (5, "м/с"), (72, "км/ч")]); self.assertEqual(r, [(10.0, "м/с"), (5, "м/с"), (20.0, "м/с")])      # верный пример не тронут
    def test_S67(self):
        r = S.limits(["таблица.xlsx", "текст.docx"], ["текст.docx"], {"резюме": "текст.docx", "расчёт": "таблица.xlsx"}); self.assertEqual((r["missing"], r["available_scope"]), (["таблица.xlsx"], ["резюме"])); self.assertIn("таблица.xlsx", r["text"])
        self.assertEqual(S.limits(["a"], ["a"], {})["text"], "всё доступно")
    def test_S68(self):
        fn = lambda f, x: eval(f, {}, {"x": x}); r = S.self_probe(fn, 7, "x > 5", "5 < x", "x < 5", "v3"); self.assertEqual(r["results"], [True, True, False]); self.assertTrue(r["pair_agrees"] and r["control_rejects"]); self.assertEqual(r["executor_version"], "v3")
        r = S.self_probe(fn, 7, "x > 5", "5 < x", "x != 0", "v3"); self.assertFalse(r["informative"])               # одинаковый ответ на все три формы — не доказательство
    def test_S69(self):
        s = S.Stages("A"); r = s.propose("B", False, "t1", "тест на 7/10"); self.assertEqual(r["active"], "A"); self.assertEqual(s.attempts()[0], {"to": "B", "status": "отклонён", "ts": "t1", "reason": "тест на 7/10"})
        s.propose("C", True, "t2"); s.rollback("A"); self.assertEqual(s.active, "A"); self.assertEqual([a["status"] for a in s.attempts()], ["отклонён", "принят"])      # попытка перехода не стёрта
    def test_S71(self):
        log = []; c = {"hypothesis": "h", "trial": "t", "return_version": "v4", "scores": {"a": 9, "b": 5, "c": 10}}
        r = S.candidate_decision(c, {"a": 8, "b": 7, "c": 8}, log); self.assertEqual((r["outcome"], r["regressions"]), ("отменён", ["b"])); self.assertGreater(r["mean"], 7.9); self.assertEqual(log[0]["return_version"], "v4")
        self.assertEqual(S.candidate_decision(dict(c, scores={"a": 9, "b": 7, "c": 10}), {"a": 8, "b": 7, "c": 8}, log)["outcome"], "принят")
if __name__ == "__main__": unittest.main()
