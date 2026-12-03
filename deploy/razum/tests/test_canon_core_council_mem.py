# -*- coding: utf-8 -*-
"""Ядро: council_run (C10G-6WOLC57TD47-*, R47H3AXZU3GC-*), longctx (A5KFT3VDPG7G-*, OAGOK963NWNM-*, KTWMZ2MI35EN-*)."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import council_run as R, longctx as L, forecast_p03 as F

def run(**k): return R.Run("Сколько стоит проект?", "Оценить стоимость проекта X", sources=["d1", "d2"], **k)
class TC(unittest.TestCase):
    def test_panel_cap(self):                                             # 8PFD32, 3TIIL4
        self.assertEqual([R.panel(5, w)["capacity"] for w in (7, 12, 20)], [35, 60, 100])
        for m, w in ((1, 5), (11, 5), (5, 0), (5, 21), (2.5, 3)): self.assertFalse(R.panel(m, w)["ok"])
        self.assertEqual(R.conclusions_cap(5, 7), 35); self.assertFalse(R.stop_by_majority([3, 1, 1])["stop"])
    def test_first_wave_pin(self):                                        # 13QJQ3R, C1QGAQ, 1W3PEKH, 1APDLYZ
        r = run(); ok = [{"name": "a", "qver": 1, "sources": ["d2", "d1"]}] * 3
        x = r.first_wave(ok); self.assertTrue(x["ok"]); self.assertEqual((x["original"], x["working"]), ("Сколько стоит проект?", "Оценить стоимость проекта X"))
        self.assertFalse(r.first_wave(ok + [{"name": "b", "qver": 2, "sources": ["d1", "d2"]}])["ok"]); self.assertFalse(r.first_wave([{"name": "c", "qver": 1, "sources": ["d1"]}])["ok"])
        self.assertEqual(r.run_id, run().run_id); self.assertNotEqual(r.run_id, R.Run("иное", sources=["d1", "d2"]).run_id)
        self.assertEqual(R.Run.missing_input("a", {"what": "приложение 3", "unlocks": "итоговую смету"})["missing"], "приложение 3")
    def test_claims_waves(self):                                          # ZAHGTS, 1EBFPGJ, 16C1NGA
        r = run(); r.add_claim("c1", "срок 5 мая", "дата", "d1", "v2", numbers=[5], unit="мая", applies="РФ", req="R1"); r.add_claim("c2", "цена 100", "число", None, "v1")
        self.assertEqual(r.claim_missing_fields("c1"), []); self.assertEqual(r.claim_missing_fields("c2"), ["source", "applies", "req"])
        r.evidence("c1", "d1#3"); r.evidence("c1", "d2#1", supports=False)
        with self.assertRaises(ValueError): r.record_wave(1, [{"claim": "c1", "to": "confirmed", "basis": "", "answer_part": "срок"}])
        r.record_wave(1, [{"claim": "c1", "to": "disputed", "basis": "d2#1 против", "answer_part": "срок"}]); self.assertEqual(r.claims["c1"]["state"], "disputed"); self.assertEqual(r.claims["c1"]["depends"], ["срок"])
        r.close_question("срок поставки?"); self.assertFalse(r.recheck_needed("поставки срок?")); self.assertTrue(r.recheck_needed("поставки срок?", new_evidence=True))
    def test_next_wave(self):                                             # 183XO15, 1HO04O9
        r = run(); r.remember_sum("S100", "волна2#4"); r.close_question("закрытый?")
        g = [dict(q="a", checkable=True, can_change_answer=True, impact=.3, cost=1), dict(q="b", checkable=True, can_change_answer=True, impact=.9, cost=2),
             dict(q="c", checkable=False, can_change_answer=True, impact=1, cost=1), dict(q="d", checkable=True, can_change_answer=False, impact=1, cost=1),
             dict(q="e", checkable=True, can_change_answer=True, impact=1, cost=1, needs_right="web"), dict(q="f", checkable=True, can_change_answer=True, impact=1, cost=99),
             dict(q="g", checkable=True, can_change_answer=True, impact=1, cost=1, sum_key="S100"), dict(q="закрытый?", checkable=True, can_change_answer=True, impact=1, cost=1)]
        n = r.next_wave(g, budget_left=5); self.assertEqual(n["question"], "b"); self.assertEqual(n["refs"], [("g", "волна2#4")]); self.assertEqual(len(n["skipped"]), 5)
        n2 = r.next_wave(g[2:4], 5); self.assertFalse(n2["open"]); self.assertIn("нет проверяемого", n2["stop_reason"])
        self.assertEqual(r.next_wave([g[4]], 5, rights=["web"])["question"], "e")
    def test_senior_dispute_summary(self):                                # 1FUW3M1, 1C3IPCJ, NA97F8, YYL915
        r = run(); p = r.senior_packet("A=100 vs B=120", "какая цена верна?", [{"ref": "d1#2", "relevant": True}, {"ref": "d9", "relevant": False}]); self.assertEqual((p["evidence"], p["excluded"]), (["d1#2"], 1))
        self.assertIn("факт", R.Run.dispute_kind({"kind": "fact"})); self.assertIn("новый расчёт", R.Run.dispute_kind({"kind": "estimate"})); self.assertIn("спросить", R.Run.dispute_kind({}))
        s = R.Run.summarize([{"id": "k1", "text": "длинное заключение", "caveat": "кроме РФ"}], lambda t: t[:5]); self.assertEqual((s[0]["source_id"], s[0]["original"], s[0]["caveat"]), ("k1", "длинное заключение", "кроме РФ"))
        t = R.summary("Ответ: 120.", "акт d1", "приложение 3", open_condition="НДС", dependent_on_missing=("прил. 4", "итоговая сумма")); self.assertTrue(t.startswith("Ответ: 120.")); self.assertIn("прил. 4", t)
        self.assertTrue(R.reconcile_units({"a": (2, "км"), "b": (2000, "м")})["agree"]); self.assertFalse(R.reconcile_units({"a": (2, "км"), "b": (2000, "см")})["agree"])
    def test_plan_deadline(self):                                         # DPVXGW, 17DFET5, 16TN8MZ
        self.assertEqual(len(R.PRO7), 7); self.assertEqual(sorted(x for a, b in R.PRO7 for x in range(a, b + 1)), list(range(1, 13)))
        import council_events as CE; self.assertEqual([(w["logical"][0], w["logical"][-1]) for w in CE.wave_plan("pro")["waves"]], R.PRO7)
        self.assertEqual(R.early_exit_plan(7, 5)["steps"], ["проверка фактов", "финальный синтез"]); self.assertIn("сжата", R.early_exit_plan(7, 6)["steps"][0]); self.assertFalse(R.early_exit_plan(7, 7)["ok"])
        t = [0.0]; r = R.Run("q", deadline=100, clock=lambda: t[0]); t[0] = 30; self.assertAlmostEqual(r.time_left(), 70); self.assertAlmostEqual(r.wave_budget(), 70 - 25)
        self.assertIn("неопределённость", r.final_status(False))

class TM(unittest.TestCase):
    def test_cache(self):                                                 # YQGAR5, 1LQZSGR
        t = [0]; c = L.MemCache(lambda: t[0], ttl=10); c.put("A", "d", "v1", (0, 5), "RUB", "r1")
        self.assertTrue(c.get("A", "d", "v1", (0, 5))["hit"]); self.assertFalse(c.get("B", "d", "v1", (0, 5))["hit"]); self.assertFalse(c.get("A", "d", "v2", (0, 5))["hit"]); self.assertFalse(c.get("A", "d", "v1", (0, 6))["hit"])
        c.bump_access("A"); self.assertFalse(c.get("A", "d", "v1", (0, 5))["hit"])
        c.put("A", "d", "v1", (0, 5), "RUB", "r1"); c.revoke("r1"); self.assertEqual(c.get("A", "d", "v1", (0, 5))["why"], "отозвано"); c.correct("A", "d", "v1", (0, 5), "USD", "r2"); self.assertEqual(c.get("A", "d", "v1", (0, 5))["value"], "USD")
        t[0] = 11; self.assertEqual(c.get("A", "d", "v1", (0, 5))["why"], "устарело")
    def test_readmap(self):                                               # 17TO93G, 53W5J0
        m = L.ReadMap("t1"); m.mark("d", 1, 0, 10); m.mark("d", 1, 20, 30); self.assertEqual(m.todo("d", 1, 0, 40), [(10, 20), (30, 40)]); self.assertEqual(m.todo("d", 2, 0, 5), [(0, 5)])   # новая версия — заново
        m2 = L.ReadMap.load(m.export(), lambda d: False); self.assertEqual(m2.todo("d", 1, 0, 10), [(0, 10)])   # права не подтверждены -> не восстанавливаем
        m3 = L.ReadMap.load(m.export(), lambda d: True); self.assertEqual(m3.todo("d", 1, 0, 10), [])
        self.assertEqual(L.call_capacity(8192, 500, 1000, 700), 5992); self.assertEqual(L.call_capacity(1000, 600, 600, 100), 0)
    def test_daycycle(self):                                              # 1DRK2RX
        s = {}; L.day_cycle(s, 86400 - 10, {"type": "promise", "id": "p1", "task": "T", "text": "ответить"}); L.day_cycle(s, 86400 - 5, {"type": "promise", "id": "p2", "task": "T", "text": "отправить"})
        self.assertEqual(L.day_cycle(s, 86400 + 5, {"type": "close", "id": "p2"}), ["p1"]); self.assertEqual(L.day_cycle(s, 86400 + 9, {"type": "promise", "id": "p1", "task": "T", "text": "ответить"}), ["p1"]); self.assertEqual(len(s["promises"]), 2)
    def test_forecast_mem(self):                                          # 101VC3C, IT6N2B, 1405R1M, 1E9WRJJ
        f = L.ForecastMemory(); f.publish("rain", .3, 10, episode="e1"); f.publish("rain", .8, 50, reason="новые данные", episode="e2"); f.publish("rain", .99, 95, reason="после")
        x = f.foreseen("rain", 90); self.assertEqual((x["foreseen"], x["version"], x["episode"]), (.8, 2, "e2")); self.assertEqual(f.foreseen("rain", 5)["foreseen"], None); self.assertEqual(len(f.later("rain", 90)), 1)
        self.assertAlmostEqual(F.brier([.8], [1]), .04)
    def test_episodes_short(self):                                        # 1EC7AVL, Y1X5PQ, QRO3GR
        e = L.Episodes()
        for i in range(500): e.save("e%d" % i, "A" if i % 2 == 0 else "B", "t%d" % i)
        self.assertEqual(e.open("e0", lambda p: p == "A")["text"], "t0"); self.assertEqual(e.open("e1", lambda p: p == "A")["status"], "DENIED"); self.assertEqual(e.open("zz", lambda p: True)["status"], "GAP")
        a = L.short_answer("Да, 120.", "акт d1", "d1#2", "НДС", "пересчитал"); self.assertEqual(a["text"], "Да, 120."); self.assertEqual(len(a["expand"]), 4)
        self.assertIn("недоступен", L.status_reply(None)); self.assertIn("шаг 3", L.status_reply({"task": "T", "step": 3, "id": "s1"}))
if __name__ == "__main__": unittest.main()
