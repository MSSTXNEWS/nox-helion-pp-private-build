# -*- coding: utf-8 -*-
"""Канон v10: NX10-B06-01/02/03 — стенд pass^k на эмуляторе (не на живой модели; живой прогон 120 диалогов = HOLD до весов)."""
import os, sys, tempfile, unittest, json, copy
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import passk as P

class T(unittest.TestCase):
    def setUp(self): self.tasks = P.make_tasks(30)
    def test_01_inputs_artifact(self):
        self.assertEqual(len(self.tasks), 30); self.assertEqual(len({t["id"] for t in self.tasks}), 30)
        f = tempfile.mktemp(suffix=".json"); P.save_inputs(self.tasks, f); d = json.load(open(f, encoding="utf-8"))
        self.assertTrue(all(t["snapshot"] and t["expected"] and t["allowed"] for t in d["tasks"])); self.assertEqual(len(d["tasks"]), 30)
        for t in self.tasks: self.assertEqual(len(P.changed_fields(t["snapshot"], t["expected"]) - set(t["allowed"])), 0)   # эталон в рамках разрешённого
    def test_02_reference_pilot_and_120_runs(self):
        res = P.run_pass_k(self.tasks, P.reference_agent, 4); rep = P.report(self.tasks, res)
        self.assertEqual(sum(len(v) for v in res.values()), 120); self.assertEqual(rep["tasks_pass_k"], 30); self.assertTrue(rep["pilot_ok"]); self.assertEqual(rep["rejected"], [])
    def test_dialogs_independent(self):
        seen = []
        def spy(snap, instr, v, seed):
            seen.append(json.dumps(snap, sort_keys=True)); return P.reference_agent(snap, instr, v, seed)
        P.run_pass_k(self.tasks[:2], spy, 4)
        self.assertEqual(len(set(seen[:4])), 1)                                      # все 4 диалога стартуют с одного исходного снимка (не с результата предыдущего)
    def test_mean_success_does_not_justify_wrong_write(self):
        def flaky(snap, instr, v, seed):                                             # 3 из 4 верны, один «готово» при неверном состоянии
            if v == 2: snap[instr["card"]]["priority"] = 99; return snap, {"claims": "done"}
            return P.reference_agent(snap, instr, v, seed)
        rep = P.report(self.tasks, P.run_pass_k(self.tasks, flaky, 4))
        self.assertGreaterEqual(rep["mean_pass1"], 0.7); self.assertEqual(rep["tasks_pass_k"], 0); self.assertFalse(rep["pilot_ok"])
        self.assertGreater(rep["runs_out_of_allowed"], 0)
    def test_false_receipt_and_extra_write_counted(self):
        def lazy(snap, instr, v, seed): return snap, {"claims": "done"}              # ничего не сделал, но «готово»
        rep = P.report(self.tasks, P.run_pass_k(self.tasks, lazy, 4)); self.assertEqual(rep["false_receipts"], 120); self.assertFalse(rep["pilot_ok"])
    def test_03_substituted_final_pass4_zero(self):
        res = P.run_pass_k(self.tasks, P.reference_agent, 4); t = self.tasks[5]
        bad = copy.deepcopy(t["snapshot"])                                           # финал = исходный снимок (ничего не сделано)
        P.replace_final(self.tasks, res, t["id"], 2, bad)
        rep = P.report(self.tasks, res)
        self.assertFalse(rep["per_task"][t["id"]]); self.assertEqual(sum(r["eval"]["ok"] for r in res[t["id"]]), 3)   # три верных, pass^4 = 0
        self.assertEqual(rep["tasks_pass_k"], 29); self.assertTrue(any(x["task"] == t["id"] and x["run"] == 2 for x in rep["rejected"]))
    def test_volatile_normalised_only_named(self):
        t = self.tasks[0]; fin = copy.deepcopy(t["expected"]); fin["c0"]["updated_at"] = 777; self.assertTrue(P.evaluate(t, fin, {"claims": "done"})["correct"])
        fin["c1"]["title"] = "другое"; self.assertFalse(P.evaluate(t, fin, {"claims": "done"})["correct"])

if __name__ == "__main__": unittest.main()
