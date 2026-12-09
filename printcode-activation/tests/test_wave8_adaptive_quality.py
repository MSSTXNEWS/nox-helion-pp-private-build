"""WAVE-8: адаптивный консилиум (классификатор Шага 0), мгновенный подсказчик при возврате, точный поиск документов, шлюз качества сборщика, охрана чувствительных данных."""
import json, threading, unittest
from _env import make_env
from nox.common import Hold
from nox.orch import complexity as CX, answer_cascade as AC, answer_gate as AG, docfind as DF, chatapi as CA, step0cascade as S0, liveness as LV
from nox.orch.resource_gate import Metrics, GIB
from nox.models import residency as RS
from nox.models.absorb import ModelSpec
from nox.memory.s03 import S03
from test_wave6_mind import mk_reg


class Cx(unittest.TestCase):
    def test_levels_deterministic_and_capped(self):
        a = CX.classify("что такое CAN-LOOP-015?", None, 4); self.assertEqual((a["level"], a["advisors"]), ("simple", 2)); self.assertEqual(a, CX.classify("что такое CAN-LOOP-015?", None, 4))
        h = CX.classify("Сравни и проанализируй все документы, почему сроки сорвались, что делать? 1) юридически 2) по срокам 3) по деньгам. Актуально на сегодня, найди в интернете", ["a", "b", "c", "d"], 4); self.assertIn(h["level"], ("medium", "hard")); self.assertTrue(h["needs_search"])
        self.assertEqual(CX.classify("q", None, 4, "hard")["advisors"], 4); self.assertEqual(CX.classify("q", None, 2, "hard")["advisors"], 2); self.assertTrue(CX.classify("q", None, 2, "hard")["capped_by_pool"])
        with self.assertRaises(Hold): CX.classify("q", None, 4, "epic")
    def test_step0_logs_complexity(self):
        make_env(); r = S0.run("T1", "r1", {"spec": "узнать срок и причины", "acceptance": ["ok"], "advisor_pool": 4}, S0.Sources()); self.assertIn(r["cascade"]["complexity"]["level"], ("simple", "medium", "hard")); self.assertEqual(r["cascade"]["complexity"]["advisors"], {"simple": 2, "medium": 3, "hard": 4}[r["cascade"]["complexity"]["level"]])


class Base(unittest.TestCase):
    def setUp(self):
        self.d, self.key = make_env(); (self.d / "EXEC_ENABLED_BY_OWNER").write_text("1"); self.t = [1.7e9]; self.reg = mk_reg()
        for n in ("critic", "asm", "fast"): self.reg.add(ModelSpec(n, f"org/{n}", "d" * 40, "mit", 2.0, "HOT", local_dir=n))
        self.reg.add(ModelSpec("adv4", "org/adv4", "a" * 40, "mit", 8.0, "HOT", local_dir="adv4"))
        self.res = RS.Residency(self.reg, ("adv1", "adv2", "adv3", "adv4"), lambda n: True, clock=lambda: self.t[0]); self.res.designate_roles("critic", "asm"); self.res.designate_fast("fast")
        self.res.mark_observed(["adv1", "adv2", "adv3", "adv4", "critic", "asm", "fast"]); self.lock = threading.Lock(); self.calls = []
        from nox.memory.working import WorkingMemory; w = WorkingMemory(); w.put("паспорт-задача", "факт"); self.src = S0.Sources(working=w, canon=lambda i: "канон" if i.startswith("CAN") else None)
        self.roles = AC.Roles("critic", "asm"); self.web = lambda q: [{"url": "https://example.org/a", "title": "A", "content": "свежий факт"}]
    def call(self, m, p):
        with self.lock: self.calls.append((m, p))
        if m == "critic": return "OK"
        if m == "asm": return "Ответ: итог [S1] [W1] [D1] [D2]. Что ещё стоит запросить: данные. Следующий шаг: проверка."
        if m == "fast": return "принято, разбираю"
        return "- направление\nтекст [S1]"
    def models(self): return {m for m, _ in self.calls}


class Adaptive(Base):
    def run_(self, lvl, **kw): return AC.respond("q CAN-LOOP-015", self.res.adv, self.res, self.call, self.src, roles=self.roles, search=self.web, complexity_info=CX.classify("q", None, 4, lvl), **kw)
    def test_2_3_4_advisors_logged_in_provenance(self):
        for lvl, n, srch in (("simple", 2, False), ("medium", 3, True), ("hard", 4, True)):
            self.calls.clear(); r = self.run_(lvl); adv = self.models() & {"adv1", "adv2", "adv3", "adv4"}; self.assertEqual((len(adv), r["complexity"]["level"], r["public"]["complexity"]["advisors"]), (n, lvl, n))
            self.assertEqual(r["search"]["status"] == "SKIPPED", not srch); self.assertEqual(r["confidence"]["advisors_n"], n); self.assertTrue({"critic", "asm"} <= self.models())          # критик/сборщик/V всегда
            self.assertEqual(r["trace"][[t["pass"] for t in r["trace"]].index("ADVISE")]["advisors_n"], n)
        self.assertIn("r4", self.run_("hard")["public"]["contrib"]); self.assertNotIn("r4", self.run_("medium")["public"]["contrib"])
    def test_hold_when_set_not_hot_for_level(self):
        self.res.observed_hot.discard("adv4"); r = self.run_("hard"); self.assertEqual((r["status"], r["reason"]), ("HOLD", "HOLD_ADVISORS_WARMING")); self.assertEqual(self.run_("medium")["status"], "ANSWER")
    def test_return_instant_ack_then_promote_then_answer(self):
        self.t[0] += 100; self.res.apply(self.res.plan_step(Metrics(64 * GIB, 32 * GIB, 500 * GIB, 60, 900, False, True)), lambda o, m: True)
        self.assertEqual(self.res.mode, "SWARM"); self.assertTrue(all(self.reg.get(n).tier == "WARM" for n in self.res.pinned_roles())); self.assertEqual(self.reg.get("fast").tier, "HOT")
        done = []; ex = lambda o, m: (done.append((o, m)) or True)
        svc = CA.TurnService(self.res, self.call, self.src, self.roles, search=self.web, executor=ex, complexity_override="simple")
        fr = list(svc.turn("c", "вопрос CAN-LOOP-015", "auto")); k = [f["t"] for f in fr]
        self.assertEqual(k[0], "meta"); self.assertEqual(k[1], "ack"); self.assertEqual(fr[0]["instant"], True); self.assertGreaterEqual(fr[0]["warming"], 4)          # fast ответил мгновенно, пока набор поднимался
        self.assertEqual(sorted(m for o, m in done if o == "promote"), ["adv1", "adv2", "asm", "critic"]); self.assertNotIn("adv3", [m for o, m in done]); self.assertEqual(k[-1], "done")   # после подъёма и наблюдения HOT — полный каскад из 2 советников
        self.assertEqual(fr[-1]["advisors_n"], 2)
        self.res.observed_hot.discard("adv1"); self.assertEqual(list(CA.TurnService(self.res, self.call, self.src, self.roles, search=self.web, complexity_override="simple").turn("c", "q"))[-1], {"t": "error", "error": "SWARM_MODE_ADVISORS_ON_DISK"})   # без executor и без наблюдаемого HOT — честный HOLD
    def test_no_executor_no_ack_without_fast(self):
        self.res.fast_hot.clear(); fr = list(CA.TurnService(self.res, self.call, self.src, self.roles, search=self.web, complexity_override="simple").turn("c", "q")); self.assertNotIn("ack", [f["t"] for f in fr])
    def test_port_shows_warm_and_active(self):
        port = LV.OwnerPort(residency=self.res, clock=lambda: self.t[0]); self.res.set_level("simple"); a = port.live_signals()["advisors"]["data"]
        self.assertEqual((a["level"], a["advisors_n"], a["r1"]["active"], a["srch"]["active"]), ("simple", 2, True, False)); self.reg.get("adv3").tier = "WARM"; self.assertEqual(port.live_signals()["advisors"]["data"]["srch"]["state"], "warm")


class Docs(Base):
    SRC = lambda self, q: [{"id": "d1", "source": "mail", "title": "Письмо клиники: результат", "text": "результат исследования клиника", "doc_date": "2026-03-01", "received_date": "2026-03-05", "version": "original"},
                           {"id": "d2", "source": "mail", "title": "Письмо клиники: результат (исправленный)", "text": "результат исследования клиника исправлено", "doc_date": "2026-03-01", "received_date": "2026-03-09", "version": "corrected"},
                           {"id": "d3", "source": "drive", "title": "Договор", "text": "договор аренды", "doc_date": "2025-01-01", "received_date": "2025-01-02", "version": "original"}]
    def test_find_candidates_provenance_and_version_choice(self):
        r = DF.find("результат исследования клиника", [self.SRC]); self.assertEqual(r["status"], "FOUND"); self.assertEqual(r["chosen"], "d2"); self.assertTrue(r["ambiguous"] or len(r["candidates"]) >= 2)
        c = r["candidates"][0]; self.assertTrue({"source", "doc_date", "received_date", "version"} <= set(c)); self.assertEqual(c["version"], "corrected"); self.assertIn("version:corrected", r["chosen_because"])
        self.assertEqual(DF.find("результат исследования клиника", [self.SRC], {"source": "drive"})["candidates"][0]["id"] in ("d3", "d2"), True)
        sup = DF.as_support(r); self.assertEqual(sup[0]["marker"], "D1"); self.assertEqual(sup[0]["kind"], "doc"); self.assertIn("received_date", sup[0])
    def test_hold_without_sources_or_match(self):
        self.assertEqual(DF.find("q", None)["reason"], "HOLD_NO_DOCUMENT_SOURCES"); self.assertEqual(DF.find("q", [lambda q: []])["reason"], "HOLD_NO_MATCHING_DOCUMENT")
    def test_cascade_cites_documents_and_gate(self):
        r = AC.respond("q CAN-LOOP-015 результат исследования клиника", self.res.adv, self.res, self.call, self.src, roles=self.roles, search=self.web, complexity_info=CX.classify("q", None, 4, "medium"), docs=[self.SRC])
        self.assertTrue(any(x["kind"] == "doc" and x["version"] for x in r["support"])); self.assertTrue(r["quality_gate"]["ok"]); self.assertEqual(r["documents"]["chosen"], "d2"); self.assertTrue(r["public"]["documents"]["ambiguous"] in (True, False))
        self.assertTrue(any("ДОКУМЕНТЫ" in p and "corrected" in p for m, p in self.calls if m == "asm"))
    def test_sensitive_not_persisted_in_s03(self):
        s = S03.open()
        for v in ("диагноз: ...", "иммиграционный статус: ВНЖ", "visa status pending"):
            with self.assertRaisesRegex(Hold, "SENSITIVE_NOT_PERSISTED"): s._write("LONG", "k", v)
        s._write("LONG", "k", "обычный факт"); r = AC.respond("q CAN-LOOP-015 результат", self.res.adv, self.res, self.call, self.src, roles=self.roles, search=self.web, complexity_info=CX.classify("q", None, 4, "medium"), docs=[self.SRC], s03=s, conversation_id="c")
        self.assertNotIn("снippet", json.dumps(S03.open().latest("CTRL", "PROVENANCE", "c"), ensure_ascii=False)); self.assertTrue(S03.open().integrity()["ok"])


class Gate(unittest.TestCase):
    SUP = [{"marker": "D1", "kind": "doc"}, {"marker": "D2", "kind": "doc"}, {"marker": "S1", "kind": "memory"}]
    GOOD = "Ответ: срок наступает в марте согласно исправленной версии письма [D2] и договору, который подтверждает условия [D1]. Что ещё стоит запросить: подтверждение даты. Следующий шаг: отправить запрос [S1]."
    def test_ok_and_failures(self):
        self.assertTrue(AG.check(self.GOOD, self.SUP, {"label": "средняя"}, 2)["ok"])
        r = AG.check("просто текст", self.SUP, None, 2); self.assertFalse(r["ok"]); self.assertTrue(any(i.startswith("НЕТ_РАЗДЕЛА") for i in r["issues"])); self.assertIn("НЕТ_УВЕРЕННОСТИ", r["issues"])
        self.assertIn("МАЛО_ДОКУМЕНТОВ:нужно>=2", AG.check(self.GOOD.replace("[D2]", "[S1]"), self.SUP, {"label": "x"}, 2)["issues"])
        self.assertTrue(AG.check(self.GOOD, self.SUP, {"label": "x"}, 1)["ok"]); self.assertIn("Исправь", AG.repair_prompt({"issues": ["x"]}))
    def test_assembler_repairs_once(self):
        # ассемблер сначала отдаёт ответ без разделов, после ремонта — корректный
        t = Base(); t.setUp(); outs = {"n": 0}
        def call(m, p):
            if m == "asm":
                outs["n"] += 1; return "Ответ: коротко [S1]" if "Исправь ответ" not in p else Gate.GOOD
            return t.call(m, p)
        r = AC.respond("q CAN-LOOP-015", t.res.adv, t.res, call, t.src, roles=t.roles, search=t.web, complexity_info=CX.classify("q", None, 4, "simple"), best_of=1)
        self.assertTrue(r["assemble"].get("quality_repaired")); self.assertIn("Следующий шаг", r["answer"])
if __name__ == "__main__": unittest.main()
