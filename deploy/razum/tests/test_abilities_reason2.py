# -*- coding: utf-8 -*-
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import abilities_reason2 as R

class T(unittest.TestCase):
    def test_M004(self):
        t = R.HypTree({"H1": {"temp": "high", "log": "err"}, "H2": {"temp": "low"}, "H3": {"net": "down"}})
        self.assertEqual(t.best_test(), "temp")                 # различает H1/H2
        self.assertEqual(t.observe("temp", "high"), ["H1", "H3"])  # закрыта только несовместимая H2; H3 молчит о temp
        self.assertEqual(t.rejected["H2"]["got"], "high"); self.assertIsNone(R.HypTree({"A": {"x": 1}, "B": {"x": 1}}).best_test())
    def test_M005(self):
        n = R.NSel(2, verified=["a1"]); c = [{"name": "X", "base": 9, "assumptions": ["u1", "u2"]}, {"name": "Y", "base": 6, "assumptions": ["a1"]}, {"name": "Z", "base": 7, "assumptions": ["u3"]}]
        r = n.choose(c); self.assertEqual(r["choice"], "Y"); self.assertEqual(r["rows"][0]["score"], 6)   # X: 9-4=5, Z: 5; высокий base с неподтверждёнными допущениями проигрывает
        self.assertEqual(R.NSel(2, ["a1"]).digest, r["criterion_digest"]); self.assertNotEqual(R.NSel(3, ["a1"]).digest, r["criterion_digest"])
    def test_M006(self):
        a = {"sum": 40, "date": "14 мая"}; b = {"sum": 34, "date": "14 мая"}
        r = R.consistency([a, a, b]); self.assertEqual(r["needs_review"], ["sum"]); self.assertEqual(r["agreed"], {"date": "14 мая"}); self.assertFalse(r["final_ok"])
        self.assertEqual(R.consistency([b, a, a]), r)                   # перестановка проходов не меняет итог
        self.assertTrue(R.consistency([a, a])["final_ok"]); self.assertEqual(R.consistency([a, {"sum": 40}])["needs_review"], ["date"])  # пропуск = расхождение
    def test_M010(self):
        un = R.dpll([[1], [-1]]); self.assertFalse(un["sat"])
        ok = R.dpll([[1, 2], [-1, 2], [-2, 3]]); self.assertTrue(ok["sat"]); self.assertTrue(R.verify_cnf([[1, 2], [-1, 2], [-2, 3]], ok["model"]))
        self.assertFalse(R.dpll([[1, 2], [-1, 2], [1, -2], [-1, -2]])["sat"])
        self.assertFalse(R.solve_domains({"x": range(0, 10)}, ["x>5", "x<3"])["sat"])
        r = R.solve_domains({"x": range(0, 10)}, ["x>5", "x<9"]); self.assertEqual((r["sat"], r["model"]["x"], r["verified"]), (True, 6, True))
        with self.assertRaises(ValueError): R.solve_domains({"x": [1]}, ["__import__('os').system('x')"])   # eval не исполняет код
    def test_M013(self):
        good = "xs=list(map(int,input().split()));print(*sorted(xs))"; bad = "xs=sorted(set(map(int,input().split())));print(*xs)"   # баг: теряет дубликаты
        self.assertTrue(R.check_in_sandbox(good, "3 1 3 2 1", "1 1 2 3 3")["ok"])
        r = R.check_in_sandbox(bad, "3 1 3 2 1", "1 1 2 3 3"); self.assertFalse(r["ok"]); self.assertEqual((r["stdin"], r["stdout"].strip()), ("3 1 3 2 1", "1 2 3"))
        self.assertTrue(R.sandbox_run("while True: pass", timeout=1)["timeout"])
        self.assertNotEqual(R.sandbox_run("import os;print(os.environ.get('HOME'))")["stdout"].strip(), os.environ.get("HOME", "x"))
    def test_M014(self):
        g = R.CausalGraph({"rain": 1, "sprinkler": 0, "wet": (["rain", "sprinkler"], lambda r, s: r or s), "slip": (["wet"], lambda w: w), "cost": 5})
        base = g.evaluate(); self.assertEqual((base["wet"], base["slip"]), (1, 1))
        v = g.evaluate({"rain": 0}); self.assertEqual((v["wet"], v["slip"], v["cost"], v["sprinkler"]), (0, 0, 5, 0))   # потомки пересчитаны, независимый cost цел
        self.assertEqual(g.evaluate({"wet": 0})["rain"], 1)             # do() на узле не меняет предков
        with self.assertRaises(ValueError): R.CausalGraph({"a": (["b"], lambda b: b), "b": (["a"], lambda a: a)})
    def test_M018(self):
        self.assertEqual(R.complexity({"deps": 1, "dims": ["см", "м"], "convert_only": True})["route"], "fast")
        r = R.complexity({"deps": 2, "unknowns": 1, "dims": ["кг", "с"]}); self.assertEqual((r["route"], r["incompatible_dims"]), ("deep", True))
    def test_M115(self):
        m = R.DepthMode(5, 3); [m.feed(s) for s in [4.9, 5.1, 4.2, 4.8, 3.5, 4.9]]; self.assertEqual((m.mode, m.switches), ("deep", 1))   # колебания у границы не переключают
        m.feed(2.9); self.assertEqual((m.mode, m.switches), ("fast", 2))
        n = R.DepthMode(5, 5); [n.feed(s) for s in [5.1, 4.9] * 3]; self.assertEqual(n.switches, 6)   # контр: без зазора режим дребезжит
    def test_M020(self):
        r = R.abduce([10, 10, 11, 10, 11, 40, 40], {"датчик": {"повтор": "шум", "второй датчик": 11}, "событие": {"второй датчик": 40}, "дрейф": {"повтор": "шум"}})
        self.assertEqual(r["break"]["index"], 5); self.assertEqual(r["measure"], "второй датчик"); self.assertEqual(sorted(r["causes"]), ["датчик", "дрейф", "событие"])
        self.assertIsNone(R.abduce([10, 11, 10, 11, 10, 11], {"a": {}})["break"])
    def test_M021(self):
        rules = {"публикация": ["проверено", "доступ"], "проверено": ["черновик"], "доступ": ["ключ"]}
        r = R.backward("публикация", rules, {"черновик", "ключ"}); self.assertNotIn("blocked", r); self.assertEqual(r["first"], "черновик")
        self.assertIn("blocked", R.backward("публикация", rules, {"черновик"}))   # нет ключа и нет правила -> блок, а не выдуманное действие
        self.assertIn("blocked", R.backward("a", {"a": ["b"], "b": ["a"]}, set()))
    def test_M023(self):
        spec = lambda n: n % 2 == 0; rule = lambda n: n % 4 == 0       # неверное правило «чётное = кратно 4»
        r = R.critic(rule, spec, range(0, 50)); self.assertEqual(r["counterexample"], 2)   # минимальный случай (по размеру записи)
        fixed = lambda n: n % 2 == 0; self.assertTrue(R.recheck(fixed, spec, 2)["passes"]); self.assertFalse(R.recheck(rule, spec, 2)["passes"])
        self.assertIsNone(R.critic(fixed, spec, range(50))["counterexample"])
    def test_M027(self):
        biased = lambda opts: 0; fair = lambda opts: min(range(len(opts)), key=lambda i: opts[i])
        self.assertTrue(R.position_bias(biased, "A", "B")["first_bias"]); self.assertFalse(R.position_bias(biased, "A", "B")["content_stable"])
        r = R.position_bias(fair, "A", "B"); self.assertEqual((r["first_bias"], r["content_stable"]), (False, True))
    def test_M114(self):
        self.assertEqual(R.pick_strategy("Итого 12 + 30 = 42 кг"), "пересчёт"); self.assertEqual(R.pick_strategy("Договор подписан 14 мая 2025"), "первоисточник")
        self.assertEqual(R.pick_strategy("Сервер быстрый"), "сверка источников")
    def test_M172_M173(self):
        pay = {"A": {"s1": 10, "s2": 8}, "B": {"s1": 4, "s2": 6}}; pr = {"s1": .5, "s2": .5}
        t = {"outcomes": {"o1": {"s1": .9, "s2": .1}, "o2": {"s1": .1, "s2": .9}}}
        self.assertFalse(R.should_search(pay, pr, t)["search"])          # A лучше при любом исходе -> поиск завершается
        pay2 = {"A": {"s1": 10, "s2": 0}, "B": {"s1": 0, "s2": 10}}; self.assertTrue(R.should_search(pay2, pr, t)["search"])
        sharp = {"cost": 0.5, "outcomes": {"o1": {"s1": 1, "s2": 0}, "o2": {"s1": 0, "s2": 1}}}
        costly = {"cost": 6, "outcomes": {"o1": {"s1": .6, "s2": .4}, "o2": {"s1": .4, "s2": .6}}}
        r = R.pick_test(pay2, pr, {"cheap_sharp": sharp, "rep1": costly, "rep2": costly}); self.assertEqual(r["choice"], "cheap_sharp")
        self.assertIsNone(R.pick_test(pay2, pr, {"rep": costly})["choice"])   # контр: дорогой слабый тест не берётся
if __name__ == "__main__": unittest.main()
