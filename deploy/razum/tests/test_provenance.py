# -*- coding: utf-8 -*-
"""NX10-RZN-001 тесты на синтетических ответах моделей (как в каноне v10 стр.1150-1152). Веса не нужны."""
import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ["NOX_ROOT"] = tempfile.mkdtemp()
import provenance as P, svod

A = "Документ A сообщает: население города составляет 42 тысячи человек."
B = "По данным документа A, население города составляет 42 тысячи человек."
C = "Translation of B: according to B, the city population is 42 thousand people."
D = "Перепись, проведённая отдельно, подтверждает: в городе живут 42 тысячи жителей."
NAMES = ["A", "B", "C", "D"]

class T(unittest.TestCase):
    def test_canon_two_independent(self):   # эвристический режим (нет весов): HOLD-теги, но вывод верный
        r = P.analyze(NAMES, [A, B, C, D])
        c = [x for x in r["claims"] if x["value"] == "42"][0]
        self.assertEqual(c["independent"], ["A", "D"]); self.assertEqual(c["n_independent"], 2); self.assertTrue(c["closed"])
        self.assertEqual(sorted(c["derived"]), ["B", "C"])
        self.assertEqual(r["edges"]["B"]["parent"], "A"); self.assertEqual(r["edges"]["C"]["parent"], "B")
        self.assertIn("HOLD", r["tag"])
        self.assertTrue(any("C <- B <- A" in ch for k in r["clusters"] for ch in k["chains"]))

    def test_single_ground_not_closed(self):
        r = P.analyze(["A", "B", "C"], [A, B, C])
        c = r["claims"][0]
        self.assertEqual(c["independent"], ["A"]); self.assertFalse(c["closed"]); self.assertIn("одно основание", c["verdict"])

    def test_with_weights_roles(self):      # embed + NLI подключены (синтетические веса): тот же вывод, теги без HOLD
        vec = {A: [1, 0, 0], B: [.97, .2, 0], C: [.95, .3, 0], D: [.3, 0, .95]}
        emb = lambda ts: ([vec[t] for t in ts], "fake-embed")
        nli = lambda prs: [0.9 if (p in (A, B) and h in (B, C)) or (p, h) == (A, B) else 0.2 for p, h in prs]
        r = P.analyze(NAMES, [A, B, C, D], embed=emb, nli_entail=nli)
        c = r["claims"][0]
        self.assertEqual(c["independent"], ["A", "D"]); self.assertNotIn("HOLD", r["tag"])

    def test_translation_by_embed(self):    # перевод без явной ссылки: ловится эмбеддингом (разные алфавиты + общий факт)
        e = "The city has a population of 42 thousand."
        vec = {A: [1, 0], e: [.93, .1]}
        r = P.analyze(["A", "E"], [A, e], embed=lambda ts: ([vec[t] for t in ts], "fake"))
        self.assertEqual(r["edges"]["E"]["why"], "перевод/пересказ")
        self.assertEqual(r["claims"][0]["n_independent"], 1)

    def test_dissent_27_vs_99_reaches_final(self):
        c = {"a": "Ответ: расчёт даёт значение 27 единиц.", "b": "Ответ: по моему расчёту значение 99 единиц.",
             "c": "Расчёт показывает значение 99 единиц.", "d": "Значение 99 единиц, проверено."}
        r0 = P.analyze(list(c), list(c.values()))
        self.assertEqual({v["value"] for v in r0["dissent"][0]["variants"]}, {"27", "99"})
        old = svod.ask
        try:    # тело «усредняет» и глотает меньшинство -> свод всё равно доводит оба варианта
            svod.ask = lambda *a, **k: "Итог: примерно 63 единицы."
            r = svod.svod("сколько?", c)
            self.assertIn("27", r["final"]); self.assertIn("99", r["final"]); self.assertIn("Особое мнение", r["final"])
            svod.ask = lambda *a, **k: "Расхождение: 27 против 99."
            r = svod.svod("сколько?", c); self.assertNotIn("Особое мнение", r["final"])
        finally: svod.ask = old
        self.assertIn("HOLD", r["stages"]["NX10-SVD-04"]); self.assertIn("K1", r["stages"]["NX10-SVD-04"])

    def test_minority_survives_top_cut(self):   # 6 кандидатов, меньшинство с низким рангом: должно попасть в top
        c = {f"m{i}": f"Значение {99} единиц, вариант {i} длинный ответ" * 3 for i in range(5)}; c["z"] = "27"
        captured = {}
        old = svod.ask
        try:
            svod.ask = lambda port, msgs, **k: captured.setdefault("p", msgs[-1]["content"]) and "x"
            svod.svod("сколько?", c)
        finally: svod.ask = old
        self.assertIn("27", captured["p"]); self.assertIn("РАСХОЖДЕНИЕ", captured["p"])

    def test_canon_through_svod(self):
        old = svod.ask
        try:
            svod.ask = lambda *a, **k: "42 тысячи."
            r = svod.svod("население?", dict(zip(NAMES, [A, B, C, D])))
        finally: svod.ask = old
        self.assertIn("независимых основания (A, D)", r["final"]); self.assertIn("C <- B <- A", r["final"])

if __name__ == "__main__": unittest.main()
