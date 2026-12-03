# -*- coding: utf-8 -*-
"""P1: council_events (V10E-07-01/02), planner (V10E-09-01)."""
import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import council_events as CE, planner as P

class T(unittest.TestCase):
    def test_0701(self):
        pl = {k: CE.wave_plan(k) for k in CE.PROFILES}
        self.assertEqual(pl["fast"]["n_waves"], 1); self.assertEqual(pl["deep"]["n_waves"], 5); self.assertEqual(pl["pro"]["n_waves"], 7); self.assertEqual(pl["mega"]["n_waves"], 12)
        self.assertEqual([w["logical"] for w in pl["pro"]["waves"]], [[1, 2], [3, 4], [5, 6], [7, 8], [9, 10], [11], [12]])
        for k in ("fast", "deep", "pro", "mega"):                                    # все 12 логических этапов покрыты ровно раз
            self.assertEqual(sorted(x for w in pl[k]["waves"] for x in w["logical"]), list(range(1, 13)))
        self.assertTrue(all(p["author_final"] for p in pl.values())); self.assertIn("независимая проверка", pl["fast"]["note"])
        mx = CE.wave_plan("max", extra_reasons=["не закрыта дата", "спор по сумме"])
        self.assertEqual(mx["n_waves"], 14); kinds = [w["kind"] for w in mx["waves"]]; i = kinds.index("extra")
        self.assertEqual(mx["waves"][i - 1]["logical"], [10]); self.assertEqual(mx["waves"][i + 2]["logical"], [11])  # перед независимой проверкой
        self.assertTrue(mx["why"]); self.assertEqual(CE.wave_plan("max")["n_waves"], 12)         # без причины продолжений нет
        b = CE.Budget(senior=1, reserve=0, tools=2); self.assertTrue(b.take("senior")); self.assertFalse(b.take("senior")); self.assertFalse(b.take("reserve")); self.assertTrue(b.take("tools", 2))
    def test_0702(self):
        L = CE.EventLog("r1", "pro")
        for i, m in enumerate(["glm", "opus", "body"]): L.emit(1, "c1", m, "answer", text=f"t{i}"); L.emit(1, "c1", m, "done")
        self.assertEqual([e["sequence"] for e in L.ev], list(range(1, 7)))
        n_ans, n_exp, n_ev = len(L.answers), L.expertises, len(L.ev)
        lines = list(L.stream()); last = L.ev[2]["event_id"]
        miss = list(L.stream(last)); self.assertEqual(len(miss), 3); self.assertEqual(len(lines), 6)
        L.emit(1, "c1", "glm", "answer", text="dup"); L.emit(1, "c1", "glm", "done")                  # повтор после реконнекта
        self.assertEqual((len(L.answers), L.expertises, len(L.ev)), (n_ans, n_exp, n_ev)); self.assertEqual(L.answers[(1, "glm")], "t0")
        L.stop(); self.assertIsNone(L.emit(2, "c2", "glm", "call")); self.assertEqual(len(L.ev), n_ev)
        c = CE.TestCatalog([{"id": f"T{i:02d}", "input": "x", "expected": "y", "version": "v", "command": "cmd"} for i in range(1, 28)])
        c.record("T01", "PASS", 0); c.record("T02", "FAIL", 1); r = c.report()
        self.assertTrue(r["catalog_complete"]); self.assertEqual(r["errors"], ["T02"]); self.assertEqual(len(r["skipped"]), 25); self.assertFalse(r["ok"])
        self.assertFalse(CE.TestCatalog([{"id": "T01"}]).report()["catalog_complete"])
    def test_0901(self):
        d = tempfile.mkdtemp(); path = d + "/pk.json"; ports = P.PortStatus(); pl = P.Planner(path, ports)
        order = {"idempotency_key": "K", "owner": "razum", "parent": "NX10-X", "host": "h1", "port": 8777, "contract": "v2",
                 "tasks": {"T1": {"deps": [], "artifact": "a"}, "T2": {"deps": ["T1"]}}}
        a = pl.submit(order); b = pl.submit(order); self.assertEqual(a["package_id"], b["package_id"]); self.assertTrue(b["replay"]); self.assertEqual(len(pl.pk), 1)
        cyc = dict(order, idempotency_key="K2", tasks={"A": {"deps": ["B"]}, "B": {"deps": ["A"]}}); r = pl.submit(cyc); self.assertEqual(r["status"], "REJECTED"); self.assertEqual(r["launched"], 0)
        self.assertEqual(pl.launch("K", "T2", 0)["state"], "blocked")                                    # зависимость не завершена
        self.assertEqual(pl.launch("K", "T1", 0)["why"], "статус порта не подтверждён для хоста/версии")
        ports.record("h1", 8777, "v1", True, 0); self.assertEqual(pl.launch("K", "T1", 1)["state"], "blocked")   # чужая версия контракта
        ports.record("h1", 8777, "v2", True, 0); self.assertEqual(pl.launch("K", "T1", 1)["state"], "launched")
        pl2 = P.Planner(path, ports)                                                                     # падение после постановки -> рестарт
        self.assertTrue(pl2.launch("K", "T1", 2)["replay"]); self.assertEqual(pl2.launched, [])         # второго запуска нет
        self.assertEqual(pl2.status("K")["closed"], False); pl2.finish("K", "T1"); self.assertEqual(pl2.ready("K"), ["T2"]); self.assertFalse(pl2.status("K")["closed"])
        pl2.launch("K", "T2", 3); pl2.finish("K", "T2"); self.assertTrue(pl2.status("K")["closed"])
        r = pl.submit(dict(order, idempotency_key="K3", tasks={"A": {"deps": ["ZZ"]}})); self.assertEqual(r["status"], "REJECTED")
if __name__ == "__main__": unittest.main()
