# -*- coding: utf-8 -*-
"""Доводка P0-родителей B12/B06/B13 в офлайн-части (живое — HOLD K1)."""
import os, sys, tempfile, unittest, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import cancel as C, passk as P, ledger as L, council_bridge as CB

class TB12(unittest.TestCase):
    def test_disconnect_not_cancel(self):
        c = C.Coordinator(); c.submit("a"); c.child("a", "glm"); c.lease("a", "kv", shared=False)
        r = c.disconnect("a"); self.assertFalse(r["cancelled"]); self.assertEqual(r["running"], ["glm"]); self.assertEqual(c.audit("a")["still_consumer_of"], ["kv"])
        self.assertEqual(c.gap("a", 0)["status"], "NOT_CANCELLED")
        c.cancel("a"); g = c.gap("a", 0); self.assertEqual(g["status"], "CANCELLED"); self.assertEqual(g["still_running"], []); self.assertTrue(g["within_budget"])
        tb = c.table(); self.assertEqual(tb[0]["children"], {"glm": "CANCELLED"}); n = len(tb[0]["children"]); c.child("a", "late"); self.assertEqual(len(c.table()[0]["children"]), n)
    def test_two_dialogs_bridge(self):
        c = C.Coordinator(); c.submit("A"); c.submit("B"); calls = []
        def fake_ask(e, msgs, *a, **k): calls.append(e); c.cancel("A") if len(calls) == 1 else None; return f"ответ {e}"
        from unittest import mock
        os.environ.pop("NOX_COUNCIL_ENGINE", None)
        with mock.patch.multiple(CB, ask=fake_ask, vram_plan=lambda pool, cap=3: pool[:2], council_pool=lambda p: p, trace=lambda *a, **k: None,
                                 sys_msg=lambda *a, **k: {"role": "system", "content": ""}, gather=lambda fs: ({fs[f]: f.result() for f in fs}, []),
                                 svod=lambda q, res: {"final": "итог " + ",".join(sorted(res)), "stages": {}}):
            evA = list(CB.run("q", "deep", max_stages=3, scope=(c, "A"))); evB = list(CB.run("q", "deep", max_stages=1, scope=(c, "B")))
        self.assertTrue(any('"cancelled"' in e for e in evA)); self.assertFalse(any('"event": "final"' in e for e in evA))          # отменённый — без финала
        self.assertTrue(any('"event": "final"' in e for e in evB)); self.assertEqual(c.req["B"]["state"], "ACTIVE")                 # соседний диалог жив

class TB06(unittest.TestCase):
    def test_full_report(self):
        ts = P.make_tasks(); ck = P.check_task_set(ts); self.assertTrue(ck["unique"] and ck["all_kinds"] and ck["all_have_expected_and_allowed"]); self.assertEqual(ck["n"], 30)
        res = P.run_pass_k(ts, P.reference_agent, 4); r = P.full_report(ts, res, 4, live=False)
        self.assertTrue(r["pilot_ok"]); self.assertFalse(r["accepted"]); self.assertTrue(r["status"].startswith("HOLD(K1)"))       # эмулятор пилотом не считается
        self.assertEqual(sum(v["n"] for v in r["by_kind"].values()), 30); self.assertEqual(len(r["pass_k_ci95"]), 2)
        self.assertTrue(P.full_report(ts, res, 4, live=True)["accepted"])                                                       # только как проверка логики приёмки
        res = P.replace_final(ts, res, "T01", 2, ts[0]["snapshot"]); r = P.full_report(ts, res, 4, live=True); self.assertFalse(r["accepted"]); self.assertEqual(r["tasks_pass_k"], 29)

class TB13(unittest.TestCase):
    def test_recover_and_file(self):
        d = tempfile.mkdtemp(); lg = L.OpLedger(d + "/l"); dest = d + "/out/x.txt"
        r = lg.write_file("k1", dest, "данные"); self.assertTrue(r["dest_verified"]); self.assertEqual(lg.effect_count("k1"), 1)
        r2 = lg.write_file("k1", dest, "данные"); self.assertTrue(r2["replay"]); self.assertEqual(lg.effect_count("k1"), 1)
        os.remove(dest); r3 = lg.write_file("k1", dest, "данные"); self.assertTrue(os.path.exists(dest)); self.assertEqual(lg.effect_count("k1"), 1)   # файл восстановлен, эффект один
        self.assertEqual(lg.write_file("k1", dest, "другое")["state"], "CONFLICT")
        lg.run_external("e1", lambda: 1, crash_after_call=False)
        try: lg.run_external("e2", lambda: 1, crash_after_call=True)
        except L.Crash: pass
        rep = lg.recover(); self.assertEqual(rep["ok"], ["k1"])
        self.assertIn("e2", rep["unknown"])
        p = f"{d}/l/artifacts/{lg.lookup('k1')['sha']}"; open(p, "wb").write("испорчено".encode()); self.assertEqual(lg.recover()["corrupt"], ["k1"])
if __name__ == "__main__": unittest.main()

class TWire(unittest.TestCase):
    def test_service_wiring(self):
        import razum_service as RS, common as C0
        d = tempfile.mkdtemp(); os.environ["NOX_LEDGER_DIR"] = d
        try:
            st = RS.canon_status(); self.assertTrue(all(v == "ok" for v in st["modules"].values()), st["modules"]); self.assertEqual(st["ledger"]["ok"], 0)
            a = RS.canon_ledger({"key": "k", "payload": {"x": 1}}); b = RS.canon_ledger({"key": "k", "payload": {"x": 1}})
            self.assertEqual(a["receipt_id"], b["receipt_id"]); self.assertTrue(b["replay"]); self.assertEqual(RS.canon_ledger({"key": "k", "payload": {"x": 2}})["state"], "CONFLICT")
            self.assertEqual(RS.canon_status()["ledger"]["ok"], 1)
            t = {"project": "p", "context": "c", "version": 1, "perm": "write", "key": "z"}
            self.assertTrue(RS.canon_guard({"project": "p", "version": 1, "granted": ["write"], "task": t})["allow"])
            self.assertEqual(RS.canon_guard({"project": "p", "version": 1, "granted": [], "task": t})["why"], "deny:permission")
            self.assertEqual(RS.canon_guard({"project": "p", "version": 1, "granted": ["write"], "stopped": True, "task": t})["why"], "deny:stop")
        finally: os.environ.pop("NOX_LEDGER_DIR", None)
