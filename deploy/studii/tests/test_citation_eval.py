import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import citation_eval as c
class T(unittest.TestCase):
    def setUp(self): self.Q = c.make_fixture()
    def test_fixture_shape(self):
        self.assertEqual(len(self.Q), 40); self.assertEqual(sum(q["lang"] == "ru" for q in self.Q), 20)
        self.assertEqual(sum(len(q["facts"]) for q in self.Q), 120); self.assertTrue(all(len(q["distractors"]) == 5 for q in self.Q))
        ids = [f["fact_id"] for q in self.Q for f in q["facts"]]; self.assertEqual(len(ids), len(set(ids)))
    def test_oracle_passes(self):
        r = c.aggregate([c.score(q, c.oracle_answer(q)) for q in self.Q]); self.assertTrue(r["pass"]); self.assertEqual(r["support"]["den"], 120); self.assertEqual(r["misses"], [])
    def test_distractor_cite_fails_precision(self):
        q = self.Q[0]; a = c.oracle_answer(q); a[0]["cites"] = list(q["distractors"])[:1]
        s = c.score(q, a); self.assertLess(s["precision"][0], s["precision"][1]); self.assertEqual(s["misses"][0]["kind"], "ссылка не подтверждает"); self.assertIsNotNone(s["misses"][0]["fragment"])
    def test_swap_drops_support(self):
        q2 = c.swap_to_similar(self.Q[0]); s = c.score(q2, c.oracle_answer(self.Q[0])); self.assertEqual(s["support"][0], 2); self.assertEqual(s["support"][1], 3)
    def test_empty_answer_fails_coverage(self):
        r = c.aggregate([c.score(q, []) for q in self.Q]); self.assertEqual(r["coverage"]["value"], 0.0); self.assertFalse(r["pass"])
if __name__ == "__main__": unittest.main()
