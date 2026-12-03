# -*- coding: utf-8 -*-
import os, sys, importlib, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import abilities_registry as R

class T(unittest.TestCase):
    def test_counts_and_modules(self):
        s = R.summary(); self.assertEqual(s["total"], 202); self.assertEqual(s["closed"], len(R.READY)); self.assertEqual(s["open"], 202 - len(R.READY))
        for i, (m, t) in R.READY.items():
            importlib.import_module(m); self.assertTrue(os.path.exists(os.path.join(os.path.dirname(__file__), "..", t)), t)
        self.assertEqual(R.registry()["M003"]["status"], "ready_mech/HOLD(K1)"); self.assertEqual(R.registry()["M011"]["status"], "ready")
        self.assertEqual(R.registry()["M008"]["status"], "OPEN")
    def test_every_test_mentions_id(self):   # каждая ready-способность имеет тест с её номером
        for i, (m, t) in R.READY.items():
            src = open(os.path.join(os.path.dirname(__file__), "..", t), encoding="utf-8").read()
            self.assertTrue(f"M{int(i[1:]):03d}" in src or any(f"_{i}" in src for _ in [0]) or i in src, i)
    def test_soul_and_new_modules(self):
        s = R.summary(); self.assertEqual(s["S"]["total"], 71); self.assertEqual(s["S"]["closed"], len(R.S_READY))
        for i, (m, t) in R.S_READY.items():
            importlib.import_module(m); src = open(os.path.join(os.path.dirname(__file__), "..", t), encoding="utf-8").read(); self.assertIn(i, src)
        self.assertEqual(R.registry()["M121"]["status"], "ready_mech/HOLD(K1)"); self.assertEqual(R.registry()["M004"]["status"], "ready"); self.assertEqual(R.s_registry()["S01"]["status"], "OPEN")
        self.assertTrue(set(R.HOLD_K1) <= set(R.READY) and set(R.S_HOLD_K1) <= set(R.S_READY))   # HOLD только у закрытых
if __name__ == "__main__": unittest.main()
