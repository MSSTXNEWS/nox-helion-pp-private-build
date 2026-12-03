# -*- coding: utf-8 -*-
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import abilities_soul as S

class T(unittest.TestCase):
    def test_S09(self):
        s = S.Spotlight(); s.submit("отчёт", 2); r = s.submit("срочный запрос", 9); self.assertEqual(r["focus"], "срочный запрос"); self.assertIn("вытеснено", s.parked[0]["why"])
        s.submit("мелочь", 1); self.assertEqual(s.finish(), ("отчёт", 2)); self.assertEqual([p["name"] for p in s.parked], ["мелочь"])   # отложенная ветвь доступна
        t = S.Spotlight(); t.submit("a", 5); t.submit("b", 5); self.assertEqual(t.focus[0], "a")        # равная срочность не отбирает фокус
    def test_S12(self):
        ev = [{"id": "e1", "day": "d1", "what": "x"}, {"id": "e2", "day": "d1", "what": "y"}]; a = S.build_day(ev); b = S.build_day(ev, a); self.assertEqual((len(a), a, b == a), (2, a, True))
        self.assertEqual(len(S.build_day(ev + [{"id": "e3", "day": "d2", "what": "z"}], a)), 3); self.assertTrue(all(m["src"] for m in a))
    def test_S13(self):
        m = [{"id": 1, "text": "мост ремонт", "project": "A"}, {"id": 2, "text": "мост секретный", "project": "B"}]
        self.assertEqual(S.recall("мост", m, "A"), [1]); self.assertEqual(S.recall("мост", m, "A", ["B"]), [1, 2])
    def test_S14(self):
        self.assertEqual(S.retention(1, 365, pinned=True), 1.0); self.assertLess(S.retention(1, 365), 0.001)
        self.assertEqual(S.retention(.5, 10, emotion=0), S.retention(.5, 10, emotion=1))     # яркость не повышает важность
    def test_S15(self):
        c = S.Curiosity(); self.assertTrue(c.wonder("Когда выйдет версия 5?", "v5")["new"]); self.assertFalse(c.wonder("выйдет версия 5 когда", "v5")["new"]); self.assertEqual(len(c.open), 1)
        self.assertEqual(c.learn("v5", "1 июня", ["версия", "выйдет"])["closed"], 1); self.assertEqual(len(c.open), 0); self.assertEqual(c.wonder("когда выйдет версия 5", "v5")["state"], "closed")
    def test_S17(self):
        b = S.Boredom(); self.assertTrue(b.may_research("X", "h1")["allow"]); self.assertFalse(b.may_research("X", "h1")["allow"]); self.assertTrue(b.may_research("X", "h2")["allow"])
    def test_S24(self):
        flag = {"f": False}; p = S.Promises(); p.promise("p1", "файл", lambda: flag["f"]); self.assertEqual(p.remind("p1")["state"], "open"); self.assertEqual(p.verify("p1")["state"], "open")
        flag["f"] = True; self.assertEqual(p.verify("p1")["state"], "kept")
    def test_S25(self):
        r = S.Ritual(); n = [0]; mk = lambda: n.__setitem__(0, n[0] + 1) or n[0]
        self.assertTrue(r.evening("2026-12-01", mk)["created"]); self.assertFalse(r.evening("2026-12-01", mk)["created"]); self.assertEqual(n[0], 1); self.assertTrue(r.evening("2026-12-02", mk)["created"])
    def test_S33(self):
        r = S.update_eta(12, 15, 2, 10); self.assertEqual((r["next_estimate"], r["cause"]), (12, "очередь")); self.assertIsNone(S.update_eta(12, 12, 0, 10)["cause"])
    def test_S34(self):
        self.assertTrue(S.dialog_duration("2026-03-29T01:30", "2026-03-29T05:30", "Europe/Berlin")["valid"])
        r = S.dialog_duration("2026-03-01T10:00", "2026-03-01T09:00", "UTC"); self.assertFalse(r["valid"])
        self.assertEqual(S.dialog_duration("2026-03-01T10:00", "2026-03-01T12:00", "Europe/Moscow", "UTC")["seconds"], 18000)
        self.assertEqual(S.daily_key("2026-03-01T22:30:00", "Europe/Moscow"), "2026-03-02")
    def test_S42(self):
        self.assertAlmostEqual(S.mood_level(0, 0, 1, 1800), .5); self.assertLess(S.mood_level(0, 0, 1, 3 * 3600), .02); self.assertEqual(S.mood_level(.2, 0, 1, 0), 1.2)
        self.assertEqual(S.mood_level(0, 100, 1, 50), 1)    # время раньше всплеска не даёт «отрицательного» затухания
    def test_S45(self):
        a = S.Achievements(); self.assertEqual([a.add("t1", True), a.add("t2", False), a.add("t3", True), a.add("t1", True)], [1, 1, 2, 2]); self.assertEqual([l["delta"] for l in a.log], [1, 0, 1, 0])
    def test_S57(self):
        o = S.reminders({"date": "2020-05-01", "kind": "once"}, "2026-05-01"); y = S.reminders({"date": "2020-05-01", "kind": "yearly"}, "2026-05-01")
        self.assertNotEqual(o["key"], y["key"]); self.assertTrue(y["fire"] and o["fire"] is False); self.assertFalse(S.reminders({"date": "2020-05-01", "kind": "yearly"}, "2020-05-01")["fire"])
    def test_S65(self):
        self.assertTrue(S.quiet_period([], 0)["ok"]); self.assertFalse(S.quiet_period([], 3)["ok"]); self.assertFalse(S.quiet_period(["e"], 0)["ok"])
    def test_S70(self):
        L = S.Letters(); L.write("L1", "привет", 10); self.assertIsNone(L.deliver("L1", 5)); self.assertEqual(L.deliver("L1", 11), "привет"); self.assertIsNone(L.deliver("L1", 12))
        L2 = S.Letters.restore(L.snapshot()); self.assertIsNone(L2.deliver("L1", 20)); self.assertEqual(len(L2.reads), 1)      # после рестарта не доставляет заново
if __name__ == "__main__": unittest.main()
