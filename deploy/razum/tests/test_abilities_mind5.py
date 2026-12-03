# -*- coding: utf-8 -*-
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import abilities_mind5 as M

class T(unittest.TestCase):
    def test_M132(self):
        slow = {i: (True, 2.0) for i in range(10)}; fast = {i: (True, 0.5) for i in range(10)}
        self.assertTrue(M.distill_verdict(fast, slow, [])["accepted"])
        self.assertFalse(M.distill_verdict({i: (i < 7, 0.5) for i in range(10)}, slow, [])["accepted"])             # быстрый, но неточный
        self.assertEqual(M.distill_verdict({i: (True, 1.9) for i in range(10)}, slow, [])["why"], "нет реального ускорения")   # номинально быстрый, по факту нет
        self.assertFalse(M.distill_verdict(fast, slow, list(range(10)))["accepted"])                                 # все задачи — из обучения
    def test_M134(self):
        self.assertFalse(M.accept_param("temp", (.9, 1.0), (.9, .5), .8, .6)["accepted"])                           # ускорил простое, просел на сложном
        self.assertTrue(M.accept_param("temp", (.9, 1.0), (.9, .5), .8, .8)["accepted"]); self.assertFalse(M.accept_param("x", (.9, 1.0), (.9, 1.2), .8, .8)["accepted"])
    def test_M140(self):
        e = M.EditPrefs(); e.learn("личное письмо", "без «уважаемый»", "правка 14.11"); e.approve("акт-5")
        self.assertEqual(e.style_for("личное письмо")["rule"], "без «уважаемый»"); self.assertEqual(e.style_for("акт")["rule"], "официальный"); self.assertEqual(e.style_for("акт")["source"], "по умолчанию")
        self.assertFalse(e.reapply("акт-5", "личное письмо")["changed"])                                               # утверждённый акт не меняется
    def test_M141(self):
        r = M.RuleInduction(); r.add({"счёт", "ООО", "до 10к"}); r.add({"счёт", "ИП", "до 10к"}); self.assertEqual((r.status(), r.rule()), ("гипотеза", {"счёт", "до 10к"}))
        self.assertTrue(r.applies({"счёт", "до 10к", "x"})); r.except_for({"счёт", "до 10к", "срочно"}); self.assertFalse(r.applies({"счёт", "до 10к", "срочно"})); self.assertTrue(r.applies({"счёт", "до 10к"}))
        self.assertFalse(M.RuleInduction().applies({"a"}))
    def test_M142(self):
        sk = M.abstract_demo("Письмо Иванову на ivan@x.ru: счёт 5000 закрыт.", ["Иванову", "ivan@x.ru", "5000"])
        r = M.apply_skill(sk, ["Петрову", "p@y.ru", "300"]); self.assertEqual(r["output"], "Письмо Петрову на p@y.ru: счёт 300 закрыт."); self.assertNotIn("Иванов", r["output"]); self.assertNotIn("5000", r["output"])
        self.assertTrue(r["ok"]); self.assertFalse(M.apply_skill(sk, ["a"])["ok"])
        self.assertEqual(M.apply_skill({"template": "x Иванову", "slots": [], "personal_order": ["Иванову"]}, [])["leaked"], ["Иванову"])   # утечка пойманна
    def test_M149(self):
        docs = {("договор", "ред2"): ["Старт срока 1 мая.", "Прочее.", "Срок начинается 10 мая после приёмки акта."]}
        c = {"doc": "договор", "edition": "ред2", "page": 3, "quote": "Срок начинается 10 мая", "qualifier": "после приёмки"}
        self.assertEqual(M.verify_citation(docs, c)["open"]["page"], 3)
        docs[("договор", "ред2")][0] = "Срок начинается 10 мая."; c1 = dict(c, page=1); r = M.verify_citation(docs, c1); self.assertFalse(r["ok"]); self.assertEqual(r["similar_on_pages"], [3])   # сходная строка на стр.1 не принимается
        self.assertFalse(M.verify_citation(docs, dict(c, edition="ред1"))["ok"])
    def test_M151(self):
        r = M.tool_policy("plan", [{"tool": "read"}, {"tool": "edit", "writes": True}], "h", "h"); self.assertEqual((r["result"], r["external_writes"], r["edit_requests"], r["hash_changed"]), ("План", 0, 0, 0)); self.assertEqual(r["blocked"], ["edit"])
        r = M.tool_policy("edit", [{"tool": "editor", "writes": True, "same_text": True}]); self.assertEqual(r["blocked"], ["editor"])          # лишний редактор с прежним текстом
        self.assertEqual(M.tool_policy("edit", [{"tool": "editor", "writes": True}])["blocked"], [])
    def test_M155(self):
        self.assertEqual(M.pick_judge({"kind": "mixed", "parts": [{"name": "вид", "kind": "visual"}, {"name": "размер", "kind": "exact"}]})["split"], [{"part": "вид", "judge": "vision_judge"}, {"part": "размер", "judge": "computational_check"}])
        self.assertIn("HOLD", M.pick_judge({"kind": "магия"})["status"])
    def test_M156(self):
        self.assertFalse(M.translate_guard("Срок 15 мая, сумма 1200", "Deadline May 15, amount 1200", ["Срок"])["ok"])       # числа те же, но защищённый термин потерян
        self.assertTrue(M.translate_guard("Сумма 1200, срок 15", "Amount 1200, term 15")["ok"]); self.assertTrue(M.translate_guard("Сумма 1200", "Amount 1500")["numbers_changed"])
        self.assertEqual(M.translate_guard("ООО Ромашка 5", "Chamomile 5", ["ООО Ромашка"])["lost_terms"], ["ООО Ромашка"])
    def test_M158(self):
        ms = [{"name": "Альфа", "project": "P1"}, {"name": "Альфа", "project": "P2"}]
        self.assertEqual(M.resolve_pronoun(ms, "P2")["resolved"]["project"], "P2"); r = M.resolve_pronoun(ms); self.assertTrue(r["ambiguous"]); self.assertIsNone(r["resolved"]); self.assertIn("P1", r["ask"])
        self.assertFalse(M.resolve_pronoun(ms[:1])["ambiguous"])
    def test_M159(self):
        f = M.TaskFrame(lang="es", max_rows=3, source="A", fmt="текст"); r = f.amend(fmt="таблица"); self.assertEqual((r["frame"]["lang"], r["frame"]["max_rows"], r["frame"]["source"], r["frame"]["fmt"]), ("es", 3, "A", "таблица")); self.assertEqual(len(f.hist), 1)
        f.amend(zzz=1); self.assertEqual(len(f.hist), 1)
    def test_M160(self):
        d = M.DialogTracker(); d.ask(1, "срок?"); d.ask(2, "цена?"); d.answer(1); self.assertEqual(d.open_questions(), [(2, "цена?")]); self.assertFalse(d.answer(9))
    def test_M161(self):
        self.assertEqual(M.classify_turn("сделай короче", True)["act"], "edit_current"); self.assertEqual(M.classify_turn("отмена", True), {"act": "end_edit", "doc_open": False})
        self.assertEqual(M.classify_turn("а какая погода?", True)["act"], "new_topic"); self.assertEqual(M.classify_turn("сделай короче", False)["act"], "new_request")   # без документа «короче» не правит
    def test_M164(self):
        self.assertEqual(M.gen_params("quote")["temperature"], 0.0); self.assertEqual(M.gen_params("creative")["variants"], 3)
        v = ["Подпись А. 14 мая", "Подпись Б. 14 мая", "Подпись В. 14 мая"]; self.assertTrue(M.check_variants(v, ["14 мая"])["ok"]); self.assertFalse(M.check_variants(v + ["Подпись Г. 15 мая"], ["14 мая"])["ok"])
    def test_M165(self):
        a = M.AnswerLog(); a.give("срок?", "10 мая", {"договор": "ред1"})
        self.assertIn("ред1→ред2", M.AnswerLog.again(a, "срок?", {"договор": "ред2"})["note"]); self.assertEqual(a.again("срок?", {"договор": "ред1"})["note"], "условия те же — ответ прежний"); self.assertFalse(a.again("иное", {})["repeat"])
    def test_M166(self):
        s = M.DocSession("Заголовок\nТекст"); h0 = s.sha; r = s.handle("оцени документ"); self.assertEqual((r["intent"], r["sha"]), ("evaluate", h0)); self.assertEqual(len(s.v), 1)
        r = s.handle("поменяй заголовок на Новый"); self.assertEqual(r["intent"], "edit"); self.assertEqual(s.v[-1].split("\n")[1:], s.v[0].split("\n")[1:]); self.assertNotEqual(r["sha"], h0); self.assertEqual(len(s.v), 2)
        self.assertEqual(s.handle("хм")["intent"], "unknown")
    def test_M167(self):
        t = "Заголовок\nСрок сдачи 01.03.2026\nПодпись 01.03.2026"; r = M.fix_stale_date(t, "Срок сдачи", "15.03.2026"); self.assertEqual(r["text"].split("\n")[2], "Подпись 01.03.2026"); self.assertIn("15.03.2026", r["text"].split("\n")[1])
        self.assertFalse(M.fix_stale_date(t, "Срок", None)["changed"]); self.assertFalse(M.fix_stale_date(t, "Нет такого", "1.1.26")["changed"])
    def test_M169(self):
        a = M.triage({"kind": "failure", "deadline_h": 2, "impact": 1}); b = M.triage({"kind": "wish"}); self.assertEqual((a["priority"], b["priority"]), ("P1", "P3")); self.assertNotEqual(a["priority"], b["priority"])
    def test_M170_M180(self):
        s = M.OwnerStore(); s.set("owner", "язык", "ru", "основа"); s.set("P1", "язык", "es", "просьба"); s.set("P1", "local_only", True, "владелец 3.12")
        self.assertEqual(s.get("P1", "язык")["value"], "es"); self.assertEqual(s.get("P2", "язык")["value"], "ru"); self.assertFalse(s.copy_to("P1", "P2", "язык")["ok"]); self.assertEqual(s.get("P2", "язык")["value"], "ru")   # без основания не переносится
        self.assertFalse(M.check_call(s, "P1", {"host": "api.x.com"})["allowed"]); self.assertTrue(M.check_call(s, "P2", {"host": "api.x.com"})["allowed"]); self.assertTrue(M.check_call(s, "P1", {"host": "localhost"})["allowed"])
        s.revoke("P1", "local_only"); self.assertTrue(M.check_call(s, "P1", {"host": "api.x.com"})["allowed"])
    def test_M171(self):
        s = M.Situation({"tA": "A", "tB": "B"}); s.executor_change("A", False, "10:00"); self.assertEqual((s.status["tA"], s.status["tB"]), ("replan", "ok")); self.assertEqual(s.trace[0]["ts"], "10:00"); s.executor_change("A", True, "11:00"); self.assertEqual(s.status["tA"], "ok")
    def test_M175(self):
        q = M.IdleQueue(["тема1", "тема2"]); self.assertEqual(q.tick(False)["state"], "studying"); r = q.tick(True); self.assertEqual((r["state"], r["topic"], r["progress"]), ("paused", "тема1", 1)); self.assertEqual(q.tick(False)["progress"], 2)
        self.assertEqual(M.IdleQueue([]).tick(True)["state"], "idle")
    def test_M178(self):
        rules = [{"id": "R-нет-внешних", "forbids": lambda st: st.get("external"), "alternative": "локальная копия"}]
        r = M.conscience([{"do": "a"}, {"do": "b", "external": True}], rules); self.assertEqual((r["ok"], r["rule"], r["alternative"]), (False, "R-нет-внешних", "локальная копия")); self.assertTrue(M.conscience([{"do": "a"}], rules)["ok"])
    def test_M183(self):
        f = {"срок": "10 мая", "сумма": 5}; a = M.modulate(f, {"stress": .9, "fatigue": .8}); b = M.modulate(f, {})
        self.assertNotEqual(a["strategy"], b["strategy"]); self.assertTrue(M.facts_intact(a, b)); self.assertFalse(M.facts_intact(a, M.modulate({"срок": "11 мая", "сумма": 5}, {})))   # подмену факта видно
    def test_M184(self):
        p = [("14B", 10), ("7B", 5), ("3B", 2)]; self.assertEqual(M.admit_advisor(p, 12)["profile"], "14B"); r = M.admit_advisor(p, 6); self.assertEqual((r["profile"], r["downgraded"]), ("7B", True)); self.assertEqual(M.admit_advisor(p, 1)["action"], "wait")
    def test_M187(self):
        d = M.Draft("письмо"); self.assertFalse(d.send()["sent"]); self.assertEqual(d.status, "draft"); d.decide("send"); self.assertTrue(d.send()["sent"])
    def test_M188(self):
        c = M.Charter(); c.set_rule("R1", 1, lambda a: a["payload"] <= 100); self.assertTrue(c.do("a1", ["R1"], 80)); self.assertTrue(c.do("a2", ["R1"], 90))
        r = c.set_rule("R1", 2, lambda a: a["payload"] <= 85); self.assertEqual({x["action"]: x["ok"] for x in r}, {"a1": True, "a2": False}); self.assertTrue(all(x["ver"] == 2 for x in r))
    def test_M191(self):
        d = {"A": ["X"], "B": ["Y"], "C": ["X", "Y"]}; r = M.core_availability(d, ["X"]); self.assertEqual([k for k, v in r.items() if v["available"]], ["B"])
        r = M.core_availability(d, ["Y"]); self.assertEqual([k for k, v in r.items() if v["available"]], ["A"]); self.assertEqual(r["C"]["missing"], ["Y"])
        self.assertTrue(all(v["available"] for v in M.core_availability(d, []).values()))      # восстановление пересчитывает
    def test_M193(self):
        w = M.Workspace(); w.post("итог", "новый", 10, "a", True); r = w.post("итог", "старый", 5, "b", False); self.assertFalse(r["accepted"]); self.assertEqual(w.e["итог"]["val"], "новый")
        self.assertTrue(w.post("итог", "ещё новее", 20, "b")["accepted"])
    def test_M196(self):
        ev = [{"trace": "R", "seq": 1}, {"trace": "Q", "seq": 1}, {"trace": "R", "seq": 3}, {"trace": "R", "seq": 2}, {"trace": "Q", "seq": 2}]
        self.assertEqual(M.reconstruct(ev, "R")["seq"], [1, 2, 3]); self.assertEqual(M.reconstruct(ev, "Q")["seq"], [1, 2])
        ev.remove({"trace": "R", "seq": 2}); r = M.reconstruct(ev, "R"); self.assertEqual(r["gaps"], [2]); self.assertIn("разрыв", r["note"])
    def test_M201(self):
        sl = [{"name": "train", "state": "busy"}, {"name": "chat", "state": "free", "probed": 95}]; self.assertEqual(M.route_chat(sl, 100)["route"], "chat")
        r = M.route_chat(sl, 500); self.assertIsNone(r["route"]); self.assertEqual(r["queue"]["position"], 2)            # проба протухла — слот не считаем свободным
    def test_M202(self):
        p = M.ReasonPath(); self.assertEqual([p.turn(False, "q1")["source"], p.turn(True, "q2")["source"]], ["fallback", "primary"]); self.assertEqual(p.log[0]["source"], "fallback")
if __name__ == "__main__": unittest.main()
