# -*- coding: utf-8 -*-
import os, sys, tempfile, time, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import abilities_selfbuild as B

class T(unittest.TestCase):
    def test_M121_M124(self):
        base = {"by_skill": {"перевод": .8, "арифметика": .9}}
        r = B.gate({"score": .9, "checks": {"unit_tests": False}}, required=["unit_tests"]); self.assertFalse(r["promote"]); self.assertIn("провал обязательной проверки unit_tests", r["why"])
        self.assertTrue(B.gate({"score": .9, "checks": {"unit_tests": True}, "by_skill": {"перевод": .85, "арифметика": .9}}, required=["unit_tests"], baseline=base)["promote"])
        r = B.gate({"score": .95, "checks": {"u": True}, "by_skill": {"перевод": .95, "арифметика": .7}}, required=["u"], baseline=base); self.assertFalse(r["promote"])   # высокий средний, регресс навыка
        self.assertFalse(B.gate({"score": .85, "checks": {}})["promote"])   # граница строго выше 0,85
        d = B.skill_delta({"перевод": .8, "арифметика": .9}, {"перевод": .9, "арифметика": .8}); self.assertEqual((d["improved"], d["regressed"]), (["перевод"], ["арифметика"]))
    def test_M125(self):
        s = B.Stopper(patience=2); self.assertFalse(s.feed("a", .5)["stop"]); self.assertFalse(s.feed("b", .6)["stop"]); self.assertFalse(s.feed("c", .6)["stop"])
        r = s.feed("d", .55); self.assertTrue(r["stop"]); self.assertEqual(r["best"], ("b", .6)); self.assertIn("без", r["reason"])
        s2 = B.Stopper(2); s2.feed("a", .5); s2.feed("a", .5, new_results=False); self.assertTrue(s2.feed("a", .5, new_results=False)["stop"])
    def test_M126(self):
        l = B.ChangeLog(); l.add("temp", .7, .3, .81, .86, "ниже температура"); l.add("topk", 40, 20, .86, .85, "проба")
        self.assertEqual((l.rows[0]["param"], l.rows[0]["score_before"], l.rows[0]["score_after"]), ("temp", .81, .86)); self.assertTrue(l.verify()["ok"])
        l.rows[0]["new"] = .9; self.assertEqual(l.verify(), {"ok": False, "broken_at": 1})   # правка задним числом видна
    def test_M128(self):
        d = tempfile.mkdtemp(); a = os.path.join(d, "mod"); os.makedirs(a); out = os.path.join(d, "core.py"); open(out, "w").write("orig")
        r = B.guarded_write(out, "evil", [a]); self.assertFalse(r["written"]); self.assertEqual(open(out).read(), "orig")   # файл не тронут
        self.assertTrue(B.guarded_write(os.path.join(a, "x.py"), "ok", [a])["written"])
        self.assertFalse(B.zone_check(os.path.join(a, "..", "core.py"), [a])["allow"])   # обход через ..
        os.symlink(out, os.path.join(a, "lnk")); self.assertFalse(B.zone_check(os.path.join(a, "lnk"), [a])["allow"])   # симлинк наружу
        self.assertFalse(B.zone_check(os.path.join(a, "k.py"), [a], denied=[a])["allow"])
    def test_M127_M129(self):
        probe = lambda src: (lambda ns: (ns.get("f", lambda: None)() == 5, str(ns.get("f", lambda: None)())))(self._ex(src))
        v = B.CodeVersions("def f(): return 5", probe)
        self.assertEqual(v.propose("A", "def f(): return 5"), "passed"); self.assertEqual(v.propose("B", "def f(): return 1/0"), "rejected")
        self.assertFalse(v.activate("B")["ok"]); self.assertEqual(v.active, "v0")                 # ошибочный кандидат не активируется
        v.activate("A"); r = v.rollback("решение об откате"); self.assertEqual((r["active"], r["ok"]), ("v0", True))   # тот же запрос снова проходит контроль
        self.assertIn(("B", "rejected"), v.history()); self.assertIn(("A", "rolled_back_from"), v.history())
        self.assertFalse(B.CodeVersions("def f(): return 5", probe).rollback("x")["ok"])
    def _ex(self, src):
        ns = {}
        try: exec(src, ns); ns["f"]()
        except Exception: ns["f"] = lambda: "ERR"
        return ns
    def test_M110(self):
        conv = lambda s: float(s.replace(",", "."))             # исправленное: запятая-разделитель
        r = B.fix_resolves(conv, [("1,500", 1.5), ("15,000", 15.0)]); self.assertTrue(r["resolved"])
        self.assertFalse(B.fix_resolves(lambda s: float(s.replace(",", "")), [("1,5", 1.5), ("2,0", 2.0)])["resolved"])   # заплатка чинит исходный, ломает соседний
        self.assertFalse(B.fix_resolves(lambda s: int(s), [("1,5", 1.5)])["resolved"])
    def test_M109(self):
        l = B.ErrorLog(); l.add("E1", "unit", "10:00", "tool", "parse"); l.add("E2", "unit", "11:30", "tool", "parse"); l.add("E3", "unit", "12:00", "web", "fetch")
        g = l.groups(); self.assertEqual(len(g), 2); self.assertEqual([x for x in g if x["source"] == "tool"][0]["events"], [("E1", "10:00"), ("E2", "11:30")])
    def test_M117(self):
        n = lambda s: int(float(s.replace(",", ".")) * 1000) if "," in s else int(s)
        r = B.Rules(); self.assertTrue(r.add("normalize_g", {"ru", "es"}, lambda s: int(float(s.replace(",", ".")) * 1000), [("1,5", 1500), ("15,0", 15000)])["added"])
        self.assertEqual(r.apply("normalize_g", "1,5", "ru")["value"], 1500); self.assertEqual(r.apply("normalize_g", "15,0", "ru")["value"], 15000)
        self.assertFalse(r.apply("normalize_g", "1.5", "en")["applied"])                       # вне области
        self.assertFalse(r.add("bad", {"ru"}, lambda s: 0, [("1", 1)])["added"]); self.assertEqual(r.add("normalize_g", {"ru"}, lambda s: 1, [("x", 1)])["version"], 2)
    def test_M112(self):
        b = {"avg_len": 80, "formality": .5, "accuracy": .9}
        r = B.drift(b, {"avg_len": 50, "formality": .5, "accuracy": .9}); self.assertEqual((r["style_changed"], r["accuracy_degraded"]), (True, False))
        r = B.drift(b, {"avg_len": 80, "formality": .5, "accuracy": .8}); self.assertEqual((r["style_changed"], r["accuracy_degraded"]), (False, True))
    def test_M120(self):
        p = os.path.join(tempfile.mkdtemp(), "ds.jsonl"); ds = B.Dataset(p); rows = [{"key": "a", "q": 1}, {"key": "b", "q": 2}]
        self.assertEqual(ds.add_batch(rows)["added"], 2); self.assertEqual(ds.add_batch(rows)["added"], 0)    # повтор не дублирует
        before = open(p).read(); r = ds.add_batch([{"key": "c", "q": 3}], interrupt_after=0); self.assertFalse(r["ok"]); self.assertEqual(open(p).read(), before)   # прерывание не портит
        self.assertEqual(len(ds._read()), 2)
    def test_M123(self):
        m = B.merge_proposals([{"module": "svod", "cause": "порог NLI", "obs": "o1"}, {"module": "svod", "cause": "порог NLI", "obs": "o2"}, {"module": "svod", "cause": "другое", "obs": "o3"}])
        self.assertEqual((m[0]["count"], m[0]["observations"]), (2, ["o1", "o2"])); self.assertEqual(len(m), 2)
    def test_M122(self):
        ex = [(1, 2), (2, 4), (3, 7)]; f = lambda x: x * 2
        self.assertEqual(B.offline_eval(f, ex), B.offline_eval(f, ex)); self.assertAlmostEqual(B.offline_eval(f, ex)["score"], 2 / 3)
        self.assertNotEqual(B.offline_eval(f, ex)["set_hash"], B.offline_eval(f, ex[:2])["set_hash"])
    def test_M133(self):
        r = B.build_distill([{"id": "A", "status": "confirmed"}, {"id": "B", "status": "pending"}, {"id": "C", "status": "pending", "from": "A"}])
        self.assertEqual((r["train"], r["pending"], r["links"], r["training_runs"]), (["A"], ["B", "C"], {"C": "A"}, 0))
    def test_M139(self):
        r = B.label_trajectories([{"id": "A", "success": True, "verified": True}, {"id": "B", "success": True, "verified": False}, {"id": "C", "success": False, "verified": False, "error": "таймаут"}])
        self.assertEqual(r["positive"], ["A"]); self.assertNotEqual(r["excluded"]["B"], r["excluded"]["C"]); self.assertNotIn("A", r["excluded"])
    def test_M135(self):
        t = B.ToolLib(); self.assertFalse(t.add("bad", 1, lambda x: x, (1,), 2, ["a"])["added"])
        t.add("conv", 1, lambda x: x * 100, (2,), 200, ["единицы", "м"]); t.add("conv", 2, lambda x: x * 100.0, (2,), 200.0, ["единицы", "м"]); t.add("sort", 1, sorted, ([2, 1],), [1, 2], ["сортировка"])
        r = t.find(["Единицы"]); self.assertEqual((r["name"], r["version"], r["example"]), ("conv", 2, ((2,), 200.0))); self.assertIsNone(t.find(["рисование"]))
    def test_M143(self):
        ex = [(1, 2), (2, 4), (3, 6)]; r = B.benchmark(lambda x: x * 2, lambda x: 2 * x if x < 3 else 0, ex, train_inputs=[2])
        self.assertEqual((r["A"], r["B"]), (1.0, 2 / 3)); self.assertEqual(r["contaminated"], [2]); self.assertFalse(r["clean_comparison"])
    def test_M185(self):
        v = [{"answer": 5, "source": "S1"}, {"answer": 5, "source": "S1"}, {"answer": 7, "source": "S2", "counter_example_verified": False}, {"answer": 5, "source": "S1", "counter_example_verified": True}]
        r = B.fuse_advisors(v); self.assertEqual((r["answer"], r["refuted"]), (7, [5]))
        self.assertEqual(B.fuse_advisors([{"answer": 5, "source": "S1"}, {"answer": 5, "source": "S1"}, {"answer": 7, "source": "S2"}])["answer"], 5)
        self.assertEqual(B.fuse_advisors([{"answer": 5, "source": "S1"}, {"answer": 5, "source": "S1"}])["independent_sources"], 1)
    def test_M189(self):
        r = B.health({"a": .95, "b": .95, "svod": .3}, ["svod"]); self.assertEqual((r["status"], r["critical_bad"], r["index"]), ("DEGRADED", ["svod"], .3)); self.assertGreater(r["avg"], .7)
        self.assertEqual(B.health({"a": .9, "svod": .8}, ["svod"])["status"], "OK")
    def test_M194(self):
        c = [{"name": "A", "cost": 1, "quality": .6}, {"name": "B", "cost": 3, "quality": .9}, {"name": "C", "cost": 4, "quality": .95}]
        r = B.arbiter(c, .5); self.assertEqual((r["choice"], r["saving"]), ("A", 3)); r = B.arbiter(c, .8); self.assertEqual((r["choice"], r["rejected_cheap"]), ("B", ["A"])); self.assertIsNone(B.arbiter(c, .99)["choice"])
    def test_M195(self):
        t0 = time.time(); r = B.run_advisors({"fast": lambda: "ok", "hang": lambda: time.sleep(5), "boom": lambda: 1 / 0}, 0.5)
        self.assertLess(time.time() - t0, 2); self.assertEqual((r["done"]["fast"], r["timed_out"], r["released_slots"]), ("ok", ["hang"], ["hang"])); self.assertEqual(r["done"]["boom"], "ERR:ZeroDivisionError")
if __name__ == "__main__": unittest.main()
