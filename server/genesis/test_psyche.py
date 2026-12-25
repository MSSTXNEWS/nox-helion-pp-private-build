import unittest
from psyche import Psyche, NAMES, MODES

class T(unittest.TestCase):
    def test_count(self):
        self.assertEqual(len(NAMES), 24); self.assertEqual(len(MODES), 16)
    def test_range_and_decay(self):
        p = Psyche(now=0)
        for _ in range(50): p.event("failure", 5, now=0)
        self.assertTrue(all(0 <= x <= 1 for x in p.v.values())); self.assertTrue(p.policy()["switch_strategy"])
        p.decay(now=36000); self.assertLess(p.v["фрустрация"], 0.11)
    def test_research(self):
        p = Psyche(now=0)
        for _ in range(3): p.event("novelty", now=0); p.event("failure", now=0)
        self.assertTrue(p.policy()["research"])
    def test_modes(self):
        m = Psyche(now=0).modes("Почему сломалась система? Составь план")
        self.assertIn("причинное", m); self.assertLessEqual(len(m), 3)

if __name__ == "__main__":
    unittest.main()
