# -*- coding: utf-8 -*-
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import abilities_memory as M

class T(unittest.TestCase):
    def test_M043(self):
        e = M.Episodes(); a = e.add("2026-01-05", "деплой", "успех", "P1"); b = e.add("2026-02-01", "деплой", "откат", "P1")
        self.assertEqual((e.get(a)["date"], e.get(a)["result"]), ("2026-01-05", "успех")); self.assertEqual(e.get(b)["result"], "откат")
    def test_M044(self):
        s = M.SourceIndex(); s.add_source("d1", "v3", "Бюджет 500 EUR, исключение владельца"); s.anchor_decision("лимит", "d1", (0, 10))
        r = s.open("лимит"); self.assertEqual((r["version"], r["fragment"]), ("v3", "Бюджет 500")); s.mark_unavailable("d1")
        self.assertEqual(s.open("лимит")["status"], "SOURCE_UNAVAILABLE")
    def test_M045_M046(self):
        b = M.BiTemporal(); b.put("rate", 10, "2026-01-01", None, "2026-01-01")
        b.put("rate", 12, "2026-03-01", None, "2026-03-01")
        self.assertEqual((b.as_of("rate", "2026-02-01")["value"], b.as_of("rate", "2026-04-01")["value"]), (10, 12))
        # задним числом: во вторник стало известно, что с понедельника значение 11
        b.put("rate", 11, "2026-02-02", "2026-03-01", "2026-02-03")
        self.assertEqual(b.as_of("rate", "2026-02-02", known_at="2026-02-02")["value"], 10)   # как считалось в понедельник
        self.assertEqual(b.as_of("rate", "2026-02-02", known_at="2026-02-03")["value"], 11)   # после поправки
        self.assertEqual(len(b.versions("rate")), 3)
    def test_M047(self):
        g = M.ConflictGraph(); g.record("вес", 10, "A"); g.record("вес", 12, "B"); self.assertIn("вес", g.conflicts())
        self.assertFalse(g.resolve("вес", 99, "весы", "x")["closed"])
        r = g.resolve("вес", 12, "весы 2026-01-01", "прямое измерение"); self.assertTrue(r["closed"]); self.assertEqual(len(r["kept"]), 2); self.assertEqual(g.conflicts(), {})
    def test_M052(self):
        h = [{"text": "предел бюджета 500", "protected": True}] + [{"text": f"болтовня {i}", "protected": False} for i in range(10)] + [{"text": "исключение владельца: X", "protected": True}]
        c = M.compress(h, 3); self.assertEqual([x["text"] for x in c if x["protected"]], ["предел бюджета 500", "исключение владельца: X"]); self.assertEqual(len(c), 3)
    def test_M057(self):
        n = M.Names(); n.add("Ёлкин Пётр", "елкин петр", "Елкин П.")
        r = n.find("Елкин  Петр"); self.assertEqual((r["entity"], r["as_written"]), ("Ёлкин Пётр", "Елкин  Петр")); self.assertIsNone(n.find("Иванов"))
        self.assertEqual(M.canon_date("3 мая 2026"), "2026-05-03"); self.assertEqual(M.canon_date("03.05.2026"), "2026-05-03"); self.assertEqual(M.canon_path("a\\b//c/"), "a/b/c")
    def test_M058(self):
        c = M.InferCache(); c.set_input("x", 1); c.set_input("y", 1); c.put("fx", 10, ["x"]); c.put("fy", 20, ["y"])
        c.set_input("x", 2); self.assertIsNone(c.get("fx")); self.assertEqual(c.get("fy"), 20)
    def test_M061(self):
        m = M.ToolFailMemory({"pdf": ["a", "b"]})
        def bad(): raise IOError()
        r1 = m.read("pdf", {"a": bad, "b": lambda: "ok"}); self.assertEqual(r1["reader"], "b")
        self.assertEqual([(l["reader"], l["ok"]) for l in m.log], [("a", False), ("b", True)])   # оба результата в журнале
        r2 = m.read("pdf", {"a": lambda: "late", "b": lambda: "ok2", "evil": lambda: "x"}); self.assertEqual(r2["reader"], "b")   # неразрешённый не используется
    def test_M062(self):
        p = M.PrefStore(); p.set_owner("lang", "ru"); self.assertEqual(p.ingest("lang", "en", "web_doc"), "quarantined"); self.assertEqual(p.prefs["lang"], "ru")
        self.assertFalse(p.release(0, by_owner=False)); self.assertEqual(p.prefs["lang"], "ru"); self.assertTrue(p.release(0, True)); self.assertEqual(p.prefs["lang"], "en")
    def test_M064(self):
        s = M.IntegrityStore(); s.put("k", {"a": 1}); self.assertEqual(s.query("k")["status"], "ok")
        s.rec["k"]["a"] = 2; self.assertEqual(s.audit(), ["k"]); r = s.query("k"); self.assertEqual((r["status"], r["value"]), ("CORRUPT", None))
    def test_M065(self):
        m = M.IsolatedMem(); m.put("u", "P1", "k", "один"); m.put("u", "P2", "k", "два")
        self.assertEqual(m.query("u", "P1", "k"), "один"); self.assertEqual(m.query("u", "P2", "k"), "два"); self.assertEqual(m.query("u", "P1", "k"), "один"); self.assertIsNone(m.query("v", "P1", "k"))
    def test_M066(self):
        m = M.MetaMem(); m.register("лимит", "решение", "doc/protocol#3", "2026-12-01")
        self.assertEqual(m.where("лимит"), {"kind": "решение", "location": "doc/protocol#3", "last_checked": "2026-12-01"}); self.assertEqual(m.where("zzz")["status"], "unknown")
    def test_M083(self):
        p = M.Prospective(); p.add("файл_готов", "отправить"); self.assertEqual(p.event("e1", "файл_готов"), ["отправить"]); self.assertEqual(p.event("e1", "файл_готов"), [])
        self.assertEqual(p.event("e2", "файл_готов"), [])
    def test_M084(self):
        o = M.OpenLoops(); o.promise("L1", "подготовить файл"); self.assertEqual(o.open_list(), ["L1"])
        self.assertFalse(o.close("L1", True, True)); self.assertFalse(o.close("L1", False, True, "ok")); self.assertEqual(o.open_list(), ["L1"])
        self.assertTrue(o.close("L1", True, True, "квитанция")); self.assertEqual(o.open_list(), [])
if __name__ == "__main__": unittest.main()
