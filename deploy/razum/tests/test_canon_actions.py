# -*- coding: utf-8 -*-
"""Канон v10: actions.py — RZN-017/018/020, V10E-04-06 (guard), V10E-09-02 (сверка очереди). Локальные эмуляторы, веса не нужны."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import actions as A

class T(unittest.TestCase):
    def test_017(self):
        card = {"owner": "Ира", "state": "open", "priority": 2}
        r = A.apply_with_forecast(card, {"state": ("open", "closed")}, lambda c: dict(c, state="closed"))
        self.assertTrue(r["full_success"]); self.assertEqual(r["actual"], {"state": ("open", "closed")}); self.assertEqual(r["receipt"], "FULL_SUCCESS")
        r = A.apply_with_forecast(card, {"state": ("open", "closed")}, lambda c: dict(c, state="closed", priority=1))
        self.assertFalse(r["full_success"]); self.assertEqual(r["extra"], {"priority": (2, 1)}); self.assertIn("priority:2→1", r["text"]); self.assertEqual(r["receipt"], "NO_FULL_SUCCESS")
        self.assertEqual(card["priority"], 2)                                        # исходная карточка не мутирована

    def test_018(self):
        mine = {"label": ("X", "Y")}; after_mine = {"label": "Y", "priority": 2}
        r = A.safe_undo({"label": "Y", "priority": 1}, mine, after_mine)
        self.assertEqual(r["state"], {"label": "X", "priority": 1})
        self.assertEqual({e["type"] for e in r["events"]}, {"reverted", "foreign_preserved"}); self.assertEqual(len(r["events"]), 2)
        r = A.safe_undo({"label": "Z", "priority": 2}, mine, after_mine)               # контрпроверка: чужая правка того же поля
        self.assertEqual(r["state"]["label"], "Z"); self.assertEqual(len(r["conflicts"]), 1); self.assertEqual(r["conflicts"][0]["current"], "Z")

    def test_020(self):
        r = A.verify_completion({"created": {"status": "done", "sha": "a"}, "verified": {"status": "done", "sha": "a"}, "published": {"status": "queued"}})
        self.assertEqual(r["per_stage"], {"created": "confirmed", "verified": "confirmed", "published": "pending"})
        self.assertIn("создан a", r["text"]); self.assertIn("публикация ожидает", r["text"]); self.assertNotIn("опубликован", r["text"]); self.assertFalse(r["all_done"])
        r = A.verify_completion({"created": {"status": "done", "sha": "a"}, "verified": {"status": "done", "sha": "b"}, "published": {"status": "queued"}})
        self.assertEqual(r["per_stage"]["verified"], "sha_mismatch"); self.assertIn("создан a", r["text"]); self.assertIn("проверка версии a открыта", r["text"]); self.assertIn("публикация ожидает", r["text"])
        r = A.verify_completion({"created": {"status": "done", "sha": "a"}, "verified": {"status": "done", "sha": "a"}, "published": {"status": "done", "sha": "a"}})
        self.assertTrue(r["all_done"])

    def mk(self, **o):
        t = {"key": "k1", "project": "NOX", "context": "ctx", "perm": "write", "version": 3}; t.update(o); return t
    def test_guard_revoked_after_queue(self):
        g = A.Guard("NOX", 3, {"write"}); n = []
        g.revoke("write")                                                              # отзыв между постановкой и записью
        rc = g.execute(self.mk(), lambda: n.append(1) or {"x": 1})
        self.assertEqual((rc["status"], rc["why"], n), ("refused", "deny:permission", []))
        g.granted.add("write"); rc = g.execute(self.mk(), lambda: n.append(1) or {"x": 1}); self.assertEqual(rc["status"], "done")
        rc2 = g.execute(self.mk(), lambda: n.append(1) or {"x": 1}); self.assertTrue(rc2["replay"]); self.assertEqual(len(n), 1); self.assertEqual(rc2["result_sha"], rc["result_sha"])
    def test_guard_each_check_and_timeout_reconcile(self):
        g = A.Guard("NOX", 3, {"write"}, reconcile=lambda k: True)
        for bad, why in ((dict(project="X"), "deny:project"), (dict(context=""), "deny:context"), (dict(version=2), "deny:version"), (dict(perm="admin"), "deny:permission"), (dict(risk_signal=.95), "deny:risk-needs-owner")):
            self.assertEqual(g.execute(self.mk(key="b" + why, **bad), lambda: self.fail("effect ran"))["why"], why)
        g.stop(); self.assertEqual(g.execute(self.mk(key="s"), lambda: self.fail("ran"))["why"], "deny:stop")
        rc = g.execute(self.mk(key="t", unknown_outcome=True), lambda: self.fail("двойной эффект"))   # тайм-аут: сверка фактического состояния
        self.assertEqual(rc["via"], "reconcile-actual-state")

    def test_0902(self):
        live = {"T1": {"status": "closed", "owner": "A", "acceptance": "old"}, "T2": {"status": "open", "owner": "B", "acceptance": "x"}, "T3": {"status": "open", "owner": "A"}}
        pkg = [{"id": "N1", "owner": "A"}, {"id": "N2", "owner": "A", "parent": "N1"}, {"id": "T1", "owner": "A", "acceptance": "new"},
               {"id": "T2", "owner": "A"}, {"id": "T3", "owner": "A"}, {"id": "N3", "owner": "A", "parent": "NOPE"}]
        r = A.reconcile_queue(live, pkg, 7, 7)
        self.assertEqual({(a["id"], a["op"]) for a in r["apply"]}, {("N1", "add"), ("N2", "add"), ("T1", "acceptance-only")})
        self.assertEqual([c[0] for c in r["conflicts"]], ["T2"]); self.assertTrue(any(s[0] == "N3" and "parent" in s[1] for s in r["skipped"])); self.assertTrue(any(s[0] == "T3" for s in r["skipped"]))
        self.assertTrue(A.reconcile_queue(live, pkg, 8, 7)["stale"])                  # устаревшая ревизия
        ok = A.apply_package(live, [p for p in pkg if p["id"] in ("N1", "N2", "T1")], 7, 7)
        self.assertTrue(ok["ok"]); self.assertEqual(ok["live"]["T1"]["status"], "closed"); self.assertEqual(ok["live"]["T1"]["acceptance"], "new"); self.assertEqual(ok["live"]["T2"], live["T2"])
        again = A.reconcile_queue(ok["live"], [p for p in pkg if p["id"] in ("N1", "N2", "T1")], ok["rev"], ok["rev"])
        self.assertEqual(again["apply"], [])                                           # повтор пакета: ни одного эффекта
        bad = A.apply_package(live, [p for p in pkg if p["id"] in ("N1", "N2")], 7, 7, fail_after=1)
        self.assertTrue(bad["rolled_back"]); self.assertNotIn("N1", live); self.assertIs(bad["live"], live)   # частичный отказ: живая очередь нетронута

if __name__ == "__main__": unittest.main()
