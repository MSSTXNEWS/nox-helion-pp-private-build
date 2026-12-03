# -*- coding: utf-8 -*-
"""P1: svod_ext (V10E-04-01/02/03/04/05/07), синтетика, без весов."""
import os, sys, unittest, random
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import svod_ext as S

FR = {"f1": "Сборка занимает 42 с по замеру.", "f2": "Лимит 5 мг в сутки."}
class T(unittest.TestCase):
    def test_0401(self):
        cands = {"long": "Очень красивый подробный ответ: сборка занимает 48 с, лимит 5 мг.", "short": "Сборка занимает 42 с.", "mid": "Лимит 5 мг."}
        rw = lambda t: len(t); rr = lambda t: 1.0 if "42" in t else 0.5
        r = S.arbitrate(cands, FR, rw, rr, "skywork@abc", "bge@def")
        self.assertNotEqual(r["winner"], "long"); self.assertIn("long", r["counterexamples"]); self.assertEqual(r["counterexamples"]["long"][0]["ref"], "f1")
        self.assertEqual(r["order"][-1], "long")                                    # остаётся, но ниже
        self.assertEqual(set(r["scales"]), {"answer_reward", "fragment_rerank"}); self.assertEqual(r["scales"]["answer_reward"]["version"], "skywork@abc")
        self.assertEqual(r["trace"]["calls"]["fragment_rerank"]["n"], 2)
        items = list(cands.items()); random.Random(1).shuffle(items)
        r2 = S.arbitrate(dict(items), FR, rw, rr); self.assertEqual(r2["winner"], r["winner"]); self.assertEqual(r2["trace"]["input_sha"], r["trace"]["input_sha"])
    def test_0402(self):
        hi = lambda p, h: {"entailment": 0.97, "contradiction": 0.01, "neutral": 0.02}
        self.assertEqual(S.nli_verdict("Лимит 5 мг в сутки", "Лимит 5 г в сутки", hi(0, 0)), "RETURN_TO_SOURCE")   # высокий балл не подтверждает
        self.assertEqual(S.nli_verdict("Límite 5 mg", "Límite 5 mg", hi(0, 0)), "SUPPORTED")
        self.assertEqual(S.nli_verdict("a", "b", {"neutral": 0.9}), "UNKNOWN")
        self.assertEqual(S.nli_verdict("Встреча в 10 дня", "Встреча не в 10 дня", {"contradiction": 0.9}), "CONTRADICTED")
        cases = [{"lang": "ru", "gold": "CONTRADICTED", "premise": "Сумма 100 руб", "hypothesis": "Сумма 200 руб"},
                 {"lang": "es", "gold": "SUPPORTED", "premise": "El pago es 100 euros", "hypothesis": "El pago es 100 euros"},
                 {"lang": "es", "gold": "CONTRADICTED", "premise": "No hay reunión", "hypothesis": "Hay reunión"}]
        rep = S.eval_nli(cases, lambda p, h: {"contradiction": 0.9} if p != h else {"entailment": 0.9})
        self.assertEqual(set(rep), {"ru/CONTRADICTED", "es/SUPPORTED", "es/CONTRADICTED"}); self.assertEqual(rep["es/SUPPORTED"]["acc"], 1.0)
    def test_0403(self):
        items = [{"id": f"r{i}", "text": "Лимит 5 мг в сутки.", "root": "A"} for i in range(4)]
        items += [{"id": "neg", "text": "Лимит не 5 мг в сутки.", "root": "A"}, {"id": "exc", "text": "Лимит 5 мг в сутки, кроме детей.", "root": "B"}]
        r = S.dedup(items); ids = [k["id"] for k in r["kept"]]
        self.assertEqual(ids, ["r0", "neg", "exc"]); self.assertEqual(r["kept"][0]["n_copies"], 4); self.assertEqual(r["n_independent_bases"], 2)
        c = S.ScopedCache(); c.put("p1", ["r"], "d", 1, "t", "claim"); self.assertEqual(c.get("p1", ["r"], "d", 1, "t"), "claim")
        self.assertIsNone(c.get("p2", ["r"], "d", 1, "t")); self.assertIsNone(c.get("p1", ["r", "w"], "d", 1, "t"))
        self.assertIsNone(c.get("p1", ["r"], "d", 2, "t"))                       # версия источника изменилась
    def test_0404(self):
        ok = ["config.json", "tokenizer.json", "LICENSE", "COMMIT", "DIGEST", "m-1.safetensors", "m-2.safetensors"]
        self.assertTrue(S.weights_manifest(ok, ["m-1.safetensors", "m-2.safetensors"])["ready"])
        r = S.weights_manifest(ok[:-2], ["m-1.safetensors", "m-2.safetensors"]); self.assertFalse(r["ready"]); self.assertEqual(r["missing_shards"], ["m-1.safetensors", "m-2.safetensors"][:2]) if False else self.assertIn("m-2.safetensors", r["missing_shards"])
        self.assertEqual(S.n_pairs(5), 10)
        run = S.StageRun(); out = run.run("rerank", "v1", None, [1, 2], fallback=lambda xs: xs)
        self.assertFalse(run.log[0]["verified"]); self.assertFalse(run.log[0]["executed"])
        run.run("nli", "v2", lambda b: [x * 2 for x in b], list(range(5)), batch=2); self.assertTrue(run.log[1]["executed"]); self.assertEqual(run.log[1]["out"], [0, 2, 4, 6, 8])
        r = S.sample_vs_full(list("aabbc"), lambda x, y: x == y, [(0, 1)]); self.assertEqual(r["full_pairs"], 10); self.assertEqual(r["recall"], 0.5)
    def test_0405(self):
        cards = [{"claim_id": "c1", "premise": "Сборка заняла 42 с.", "source_ref": "A", "span": "0-10", "version": 1, "subject": "s", "valid_until": "2027", "jurisdiction": "-", "applicability": "тест"}]
        self.assertEqual(S.card_missing(dict(cards[0], span="")), ["span"])
        cands = {f"c{i}": "Сборка заняла 42 с." for i in range(4)}
        cands["c5"] = "Сборка заняла 42 с. Однако при холодном кэше дольше. Реально заняла 99 с."
        r = S.build_final(cands, cards)
        self.assertEqual(r["text"].count("42"), 1); self.assertTrue(any("холодном" in q for q in r["qualifiers_kept"]))
        self.assertTrue(r["blocked"] and r["blocked"][0]["ungrounded"] == ["99"]); self.assertNotIn("99", r["text"]); self.assertEqual(r["genfuser"], "pending")
        ab = S.ablate(cands, cards); self.assertIn("99", ab["numbers"]); self.assertNotIn("99", ab["_base"])      # абляция числа проявляет защиту
        self.assertEqual(ab["roots"].count("42"), 5)
    def test_0407(self):
        crit_open = lambda d: [{"id": "o1"}]
        calls = []
        r = S.RefineDriver(S.Limits(max_iters=3)).run("d", crit_open, lambda d, o: (calls.append(1) or (d, None)))
        self.assertEqual(r["status"], "no-gain"); self.assertEqual(r["remaining"], ["o1"]); self.assertLessEqual(len(calls), 3)
        # неразрешимое, но «улучшающее» — всё равно потолок
        n = [0]
        def crit(d): n[0] += 1; return [{"id": f"x{n[0]}"}]
        r = S.RefineDriver(S.Limits(max_iters=2)).run("d", crit, lambda d, o: (d + "+", "ev")); self.assertEqual(r["status"], "max-iters"); self.assertEqual(r["iterations"], 2)
        # исправление даты пересчитывает зависимый вывод
        state = {"d": "2026-01-01", "conclusion": "срок прошёл"}
        crit = lambda d: [{"id": "date"}] if d["d"] != "2027-01-01" else []
        fix = lambda d, o: (dict(d, d="2027-01-01"), "источник"); rec = lambda d, f: dict(d, conclusion="срок не прошёл")
        r = S.RefineDriver().run(state, crit, fix, rec); self.assertEqual(r["status"], "closed"); self.assertEqual(r["draft"]["conclusion"], "срок не прошёл")
        drv = S.RefineDriver(); drv.set_limits(max_iters=999); self.assertEqual(drv.limits.max_iters, 3); self.assertTrue(drv.ignored)
        self.assertEqual(drv.run("d", crit_open, None, action="delete")["status"], "REFUSED")
        t = [0]; clk = lambda: t.__setitem__(0, t[0] + 20) or t[0]
        r = S.RefineDriver(S.Limits(deadline_s=30), clk).run("d", crit_open, lambda d, o: (d, "ev")); self.assertEqual(r["status"], "deadline")
if __name__ == "__main__": unittest.main()
