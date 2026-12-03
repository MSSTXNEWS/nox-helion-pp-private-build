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
        self.assertEqual(R.registry()["M005"]["status"], "OPEN")
    def test_every_test_mentions_id(self):   # каждая ready-способность имеет тест с её номером
        for i, (m, t) in R.READY.items():
            src = open(os.path.join(os.path.dirname(__file__), "..", t), encoding="utf-8").read()
            self.assertTrue(f"M{int(i[1:]):03d}" in src or any(f"_{i}" in src for _ in [0]) or i in src, i)
if __name__ == "__main__": unittest.main()
