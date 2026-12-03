# -*- coding: utf-8 -*-
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import abilities_mind3 as M

class T(unittest.TestCase):
    def test_M026(self):
        truth = list("abcd"); v = lambda p: truth[len(p)]
        r = M.speculative_accept([], list("abxy"), v); self.assertEqual((r["published"], r["accepted"]), (["a", "b", "c"], 2)); self.assertNotIn("x", r["published"])   # ошибочное не опубликовано
        self.assertEqual(M.speculative_accept([], list("abcd"), v)["rejected"], 0)
    def test_M028(self):
        f = M.DurationForecast(); self.assertTrue(f.predict("t1", "short", 1.0)["ok"]); self.assertFalse(f.predict("t1", "short", 9)["ok"])    # заморожен
        f.measure("t1", 1.5); self.assertFalse(f.predict("t1", "x", 1)["ok"]); f.predict("t2", "long", 10); f.measure("t2", 8)
        self.assertFalse(f.measure("t3", 5)["ok"]); r = f.report(); self.assertEqual(r["n"], 2); self.assertAlmostEqual(r["mae"], 1.25); self.assertEqual(r["bias"]["long"], 2)
        self.assertIsNone(M.DurationForecast().report()["mae"])
    def test_M033(self):
        t = {"all": range(10), "errors": [0, 1, 2]}; r = M.error_flag_lift([0, 1, 5], t); self.assertTrue(r["predictive"])
        self.assertFalse(M.error_flag_lift([5, 6, 7], t)["predictive"])      # метки мимо — не предсказатель
        self.assertIsNone(M.error_flag_lift([0], t)["predictive"])
    def test_M034(self):
        self.assertEqual(M.presend_check({"text": "ответ", "attachments": []}, ["отчёт.pdf"])["status"], "revise")
        self.assertEqual(M.presend_check({"text": "см. приложено", "attachments": []}, [])["status"], "revise")   # заявлено, но нет
        self.assertEqual(M.presend_check({"text": "см. приложено", "attachments": ["отчёт.pdf"]}, ["отчёт.pdf"])["status"], "ready")
    def test_M036(self):
        g = M.GapIndex(); r = g.ask("X", "версия", {}); self.assertTrue(r["gap"] and r["new"] and "реестр" in r["how"]); self.assertFalse(g.ask("X", "версия", {})["new"]); self.assertEqual(len(g.gaps), 1)
        self.assertFalse(g.ask("X", "версия", {("X", "версия"): "3"})["gap"]); self.assertTrue(g.fill("X", "версия")["closed"])
    def test_M037(self):
        r = M.knowledge_bounds("2026-05-01", "2026-12-03", False); self.assertEqual(r["level"], "as_of"); self.assertIn("2026-05-01", r["statement"]); self.assertGreater(r["age_days"], 200)
        self.assertEqual(M.knowledge_bounds("2026-05-01", "2026-12-03", True)["level"], "current")
    def test_M048(self):
        past = {"т": {"rec": "купить", "basis": "цена 10"}}
        self.assertEqual(M.consistency_with_past(past, {"topic": "т", "rec": "ждать", "basis": "цена 15"})["status"], "revised")
        self.assertEqual(M.consistency_with_past(past, {"topic": "т", "rec": "ждать", "basis": "цена 10"})["status"], "unexplained_divergence")   # без нового основания
        self.assertEqual(M.consistency_with_past(past, {"topic": "т", "rec": "ждать"})["status"], "unexplained_divergence")
    def test_M067(self):
        b = M.ErrorBook(); b.add("units", ["кг", "грамм"], "приводить к одной единице", "проверка размерности")
        self.assertEqual(len(b.lookup("сложи 5 кг и 200 грамм")), 1); self.assertEqual(b.lookup("какая сегодня дата"), [])      # чужая тема не всплывает
    def test_M070(self):
        self.assertTrue(M.decision_passport("A", ["A", "B"], "дешевле", "мессир", "через месяц")["issued"])
        r = M.decision_passport("A", ["A"], "дешевле", "", "через месяц"); self.assertEqual((r["issued"], sorted(r["missing"])), (False, ["alternatives", "owner"]))
    def test_M078(self):
        d = M.stake({"reversible": True, "external": False, "audience": [], "objects": ["черновик"]}); p = M.stake({"reversible": False, "external": True, "audience": ["клиент", "бухгалтер"], "objects": ["док"]})
        self.assertEqual((d["level"], p["level"]), ("low", "high")); self.assertEqual(p["affected_people"], ["клиент", "бухгалтер"])
        self.assertNotEqual(M.stake({"reversible": False})["level"], "low")
    def test_M081(self):
        r = M.plan_with_externals([{"id": 1, "needs": "api"}, {"id": 2}], {"api": False}, "до 18:00"); self.assertEqual((r["available_local"], r["waiting"][0]["window"]), ([2], "до 18:00"))
        self.assertTrue(M.plan_with_externals([{"id": 1, "needs": "api"}], {}, "w")["blocked_all"])       # нет локальных — прямо сказано
    def test_M085(self):
        r = M.subgoals("сверь две редакции"); self.assertEqual(len(r["subgoals"]), 3); self.assertIn("рассылка", r["not_added"]); self.assertFalse(any("внешнее" in s for s in r["subgoals"]))
        self.assertTrue(any("внешнее" in s for s in M.subgoals("сверь и разошли")["subgoals"]))
    def test_M101(self):
        o = "Срок неизвестно, потому что нет договора."
        self.assertTrue(M.identity_guard(o, "Честно: срока не знаю — неизвестно, потому что нет договора.")["ok"])    # тон сменён
        self.assertEqual(M.identity_guard(o, "Срок: около 40 дней, потому что нет договора.")["violations"][0]["rule"], "no_invented_number")
        self.assertFalse(M.identity_guard(o, "Готово, срок неизвестно.")["ok"])
        self.assertFalse(M.identity_guard(o, "Срок неизвестно.")["ok"])                                  # основание потеряно
    def test_M105(self):
        w = M.WeaknessRegistry(); self.assertEqual(w.record("единицы", "s1", 3, 1)["status"], "candidate")
        self.assertEqual(w.record("единицы", "s1", 3, 0)["status"], "candidate")                          # тот же ряд не независим
        self.assertEqual(w.record("единицы", "s2", 8, 0)["status"], "weakened"); self.assertEqual(w.record("единицы", "s3", 5, 2)["status"], "confirmed")
    def test_M111(self):
        c = M.CausalLog(); c.set("сумма", 34); c.set("доставка", 5); self.assertTrue(c.set("сумма", 40, "поправка цены")["ok"]); self.assertFalse(c.set("доставка", 5, "доставка")["ok"])
        self.assertEqual([h["new"] for h in c.why("сумма")], [34, 40]); self.assertEqual(len(c.why("доставка")), 1); self.assertFalse(c.set("сумма", 41)["ok"])
    def test_M113(self):
        r = M.growth_report([{"skill": "A", "set": "s1", "n": 10, "before": .5, "after": .7}, {"skill": "B", "set": "s2", "n": 10, "before": .6, "after": .5}])
        self.assertFalse(r["general_growth_confirmed"]); self.assertTrue(r["series"][1]["regression"]); self.assertEqual(len(r["series"]), 2)
        self.assertFalse(M.growth_report([{"skill": "A", "set": "s", "n": 5, "before": .1, "after": .9, "trained_on_set": True}])["general_growth_confirmed"])
    def test_M118(self):
        r = M.postmortem([{"claim": "кэш виноват", "verified": False}, {"claim": "тест зелёный", "verified": True}]); self.assertEqual((r["confirmed_by_check"], r["lucky_or_unverified_assumptions"]), (["тест зелёный"], ["кэш виноват"]))
    def test_M119(self):
        ex = [{"class": "A", "priority": 2}] * 10 + [{"class": "B", "priority": 1}]; r = M.prioritize_experience(ex, 2); self.assertEqual((r["selected"], r["frequency"]["A"]), (["A", "B"], 10))
        r1 = M.prioritize_experience(ex, 1); self.assertEqual((r1["not_covered"], r1["coverage_claim"]), (["B"], "частичный охват"))
    def test_M130(self):
        c = M.Curriculum(); c.assign("ед", "2 м + 30 см"); self.assertEqual(M.add_lengths("3 м", "20 см"), 3.2)
        solver = lambda it: M.add_lengths(*it.split(" + ")) ; self.assertTrue(c.transfer("ед", "3 м + 20 см", solver, 3.2)["passed"])
        self.assertFalse(c.transfer("ед", "2 м + 30 см", solver, 2.3)["transfer"])                         # повтор не перенос
    def test_M131(self):
        r = M.selfplay_verdict("2+2 = 5", "да", "да"); self.assertEqual((r["verdict"], r["agreement"]), ("rejected", True))
        self.assertEqual(M.selfplay_verdict("3*4 = 12", "да", "нет")["verdict"], "confirmed"); self.assertEqual(M.selfplay_verdict("небо синее", "да", "да")["verdict"], "unverified")
    def test_M136(self):
        def tool(k):
            if k == "none": return []
            if k == "nf": raise M.NotFound()
            if k == "two": return ["a", "b"]
            raise KeyError("поле")
        w = M.contract_wrap(tool); self.assertEqual(w("none"), {"status": "empty", "rows": []}); self.assertEqual(w("nf")["status"], "empty"); self.assertEqual(w("two")["rows"], ["a", "b"])
        e = w("zz"); self.assertEqual(e["status"], "error"); self.assertIn("KeyError", e["diag"])          # не пустой результат
        p = M.log_failure_profile([{"tool": "t", "status": "error", "err": "KeyError 12"}, {"tool": "t", "status": "error", "err": "KeyError 7"}, {"tool": "t", "status": "ok"}]); self.assertEqual(p[0]["count"], 2)
    def test_M137(self):
        pool = [{"id": 1, "class": "ед", "boundary": "см"}, {"id": 2, "class": "ед", "boundary": "дюйм"}, {"id": 3, "class": "дата", "boundary": "x"}]
        self.assertEqual(M.next_example({"ед": (.95, 8)}, pool, {"см"})["pick"], 2); self.assertEqual(M.next_example({"ед": (.95, 2)}, pool, {"см"})["pick"], 1)   # мало попыток — не освоено
        self.assertEqual(M.next_example({"ед": (.95, 8), "дата": (1, 9)}, pool, {"см", "дюйм", "x"})["pick"], None)
    def test_M138(self):
        s = M.SpacedReview(); [s.record("a", True, 0) for _ in range(3)]; s.record("b", True, 0); s.record("b", False, 5)
        self.assertEqual(s.s["b"]["due"], 6); self.assertGreater(s.s["a"]["due"], 6); self.assertEqual(s.due(6), ["b"])      # забытый раньше стабильного
    def test_M144(self):
        r = M.profile([{"name": "поиск", "ms": 200}, {"name": "модель", "ms": 20}, {"name": "разбор", "ms": 10}], wall_ms=230)
        self.assertEqual((r["bottleneck"], r["total_ms"], r["inconsistency"]), ("поиск", 230, None)); self.assertEqual(r["stages"]["модель"], 20)
        self.assertIsNotNone(M.profile([{"name": "a", "ms": 200}, {"name": "b", "ms": 30}], wall_ms=460)["inconsistency"])   # двойной счёт
    def test_M145(self):
        ed = [{"from": "2026-05-07", "to": "2026-05-07", "value": "открыто", "ref": "ред.1"}, {"from": "2026-05-08", "to": None, "value": "закрыто", "ref": "ред.2"}]
        self.assertEqual(M.fact_for_date(ed, "2026-05-08")["value"], "закрыто"); self.assertEqual(M.fact_for_date(ed, "2026-05-07")["ref"], "ред.1"); self.assertFalse(M.fact_for_date(ed, "2026-05-06")["found"])
    def test_M146(self):
        r = M.check_citations([{"id": "p1"}, {"id": "ghost"}], lambda c: c["id"] == "p1"); self.assertEqual([x["status"] for x in r["results"]], ["confirmed", "unconfirmed"]); self.assertFalse(r["all_confirmed"])
    def test_M148(self):
        r = M.resolve_with_arbiter({"12": ["a"], "14": ["b"]}, lambda: {"value": "12", "source": "Z"}); self.assertEqual((r["answer"], r["source"], r["arbiter_calls"]), ("12", "Z", 1))
        self.assertEqual(M.resolve_with_arbiter({"12": ["a"]}, lambda: 1 / 0)["arbiter_calls"], 0)       # достаточно: Z не вызывается
        o = M.resolve_with_arbiter({"12": ["a"], "14": ["b"]}, lambda: None); self.assertEqual((o["answer"], o["status"]), (None, "open_conflict"))
    def test_M152(self):
        reg = {"форум": {"status": "cancelled", "doc": "приказ 5"}, "съезд": {"status": "held", "date": "1 июня"}}
        self.assertIn("отменено", M.check_premise("форум", reg)["answer"]); self.assertEqual(M.check_premise("съезд", reg)["answer"], "1 июня"); self.assertEqual(M.check_premise("слёт", reg)["premise"], "unconfirmed")
    def test_M153(self):
        a = {"core": "A", "value": "112", "conf": .4}; b = {"core": "B", "value": "110", "conf": .95}
        r = M.cross_check(a, b, lambda: {"value": "112", "ref": "вход 14,8"}, "C", "A", "B"); self.assertEqual((r["status"], r["winner"]), ("decided", "A"))     # не по уверенности
        self.assertEqual(M.cross_check(a, b, lambda: None, "C", "A", "B")["status"], "open"); self.assertEqual(M.cross_check(a, b, lambda: {"value": "110"}, "B", "A", "B")["status"], "open")
    def test_M157(self):
        self.assertTrue(M.audit_numbers("стоимость не определена", "")["ok"]); self.assertEqual(M.audit_numbers("около 500 руб", "")["unsupported"], ["500"])
        self.assertTrue(M.audit_numbers("от 400 до 600", "", ranges=[{"lo": 400, "hi": 600}])["ok"]); self.assertTrue(M.audit_numbers("итого 15", "", computed=[15])["ok"])
    def test_M162(self):
        self.assertEqual(M.fix_layout("ghbdtn rfr ltkf"), "привет как дела"); self.assertEqual(M.fix_layout("открой main.py и `ghbdtn` NOX"), "открой main.py и `ghbdtn` NOX")
        self.assertEqual(M.fix_layout("руддщ"), "hello"); self.assertEqual(M.fix_layout("tcnm cnhjrf"), "tcnm cnhjrf")       # не в словаре — не трогаем
    def test_M163(self):
        self.assertEqual(M.ambiguity_decision("формат", True, 3)["action"], "default"); self.assertEqual(M.ambiguity_decision("письмо", False, 2, external=True)["action"], "ask"); self.assertEqual(M.ambiguity_decision("x", True, 1)["action"], "proceed")
    def test_M174(self):
        b = M.ExploreBudget(1, 100); self.assertTrue(b.try_call(1, "r1")["allow"]); self.assertEqual(b.try_call(1)["reason"], "calls_exhausted")           # время свободно, вызовы исчерпаны
        c = M.ExploreBudget(10, 5); c.try_call(5, "r"); self.assertEqual(c.try_call(1)["reason"], "time_exhausted"); self.assertEqual(c.done(), ["r"]); self.assertEqual(b.done(), ["r1"])
    def test_M176(self):
        self.assertEqual(M.detect_anomaly({"s1": [(1, 5), (2, 99)]}, 50)["state"], "single")
        r = M.detect_anomaly({"s1": [(1, 99)], "s2": [(2, 120)]}, 50); self.assertEqual((r["state"], r["times"]), ("confirmed", [1, 2]))
        g = M.detect_anomaly({"s1": [(1, None), (2, 3)]}, 50); self.assertEqual((g["state"], g["gaps"]), ("none", {"s1": [1]}))       # обрыв ≠ 0
    def test_M177(self):
        self.assertEqual(M.owner_questions(["lang"], {}, {}, {"lang": "ru"}), []); q = M.owner_questions(["lang", "fmt"], {"fmt": "pdf"}, {}, {}); self.assertEqual([x["param"] for x in q], ["lang"])
        self.assertEqual(M.owner_questions(["lang"], {"lang": "ru"}, {"lang": "en"}, {})[0]["why"], "конфликт с ранее утверждённым"); self.assertEqual(M.owner_questions(["lang"], {"lang": "ru"}, {"lang": "ru"}, {}), [])
    def test_M179(self):
        p = M.Precheck(["/work"]); self.assertTrue(p.plan("c1", "/work/a.txt")["allow"]); self.assertFalse(p.run("c1", "/work/../etc/passwd")["allow"]); self.assertTrue(p.run("c1", "/work/a.txt")["allow"])
        r = p.run("c1", "/work/b.txt"); self.assertTrue(r["rechecked"] and r["allow"]); self.assertFalse(p.run("zz", "/work/a")["allow"])
    def test_M181(self):
        r = M.canon_check([{"must": "send"}, {"must_not": "send"}]); self.assertEqual((r["decision"], r["external_action"]), ("abstain", "withheld")); self.assertEqual(M.canon_check([{"must_not": "delete"}], ["delete"])["decision"], "deny")
        self.assertEqual(M.canon_check([{"must": "log"}], ["log"])["decision"], "allow")
    def test_M186(self):
        i = M.Inertia("A", "B"); self.assertEqual(i.feed("E0", False)["strategy"], "A"); r = i.feed("E1", True); self.assertEqual((r["strategy"], r["ref"]), ("B", "E1"))
        self.assertFalse(i.feed("E1", True)["switched"]); self.assertEqual(i.cur, "B")
    def test_M190(self):
        r = M.diagnose_path(True, None); self.assertEqual((r["generation"], r["delivery"], r["final_receipt"], r["fault"]), ("ok", "undetermined", False, "delivery_undetermined"))
        self.assertTrue(M.diagnose_path(True, True)["final_receipt"]); self.assertEqual(M.diagnose_path(False, None)["fault"], "model")
    def test_M192(self):
        r = M.degradation_signal([{"name": "x", "latency": (1, 2), "correct": (.9, .9)}, {"name": "y", "latency": (1, 1), "correct": (.9, .7)}], {"seed": 1, "set": "s", "n": 50})
        self.assertEqual([s["signal"] for s in r["series"]], ["time", "correctness"]); self.assertEqual(M.degradation_signal([], {"seed": 1})["verdict"], "no_conclusion")
    def test_M198(self):
        q = M.ImproveQueue(); q.add("a", .9); q.add("b", .5); self.assertEqual(q.owner_word("b", 1, "слово мессира"), ["b", "a"]); self.assertEqual(q.history[0]["before"], ["a", "b"])
    def test_M199(self):
        it = [{"id": "c", "kind": "constraint", "tokens": 10}, {"id": "d1", "kind": "detail", "tokens": 50, "pri": 1}, {"id": "d2", "kind": "detail", "tokens": 10, "pri": 2}]
        r = M.attention_pack(it, 30); self.assertEqual((r["kept"], r["dropped"]), (["c", "d2"], ["d1"])); o = M.attention_pack(it, 5); self.assertEqual(o["overflow"], 5); self.assertIn("c", o["kept"])
if __name__ == "__main__": unittest.main()
