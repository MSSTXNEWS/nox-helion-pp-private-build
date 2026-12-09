import unittest
from _env import make_env, make_services

class Orch(unittest.TestCase):
    def test_taskadmin_no_duplicates_and_fence(self):
        make_env()
        from nox.orch.taskadmin import TaskAdmin; from nox.common import Hold
        a = TaskAdmin(); a.add("T1", "r1", 5, 1); a.add("T2", "r1", 1, 1, deps="T1")
        self.assertEqual([c["task_id"] for c in a.candidates()], ["T1"])            # T2 ждёт T1 (DAG)
        x = a.claim("T1", "r1", "w1")
        with self.assertRaises(Hold): a.claim("T1", "r1", "w2")                     # без дублей
        a.complete(x, "sha"); self.assertEqual([c["task_id"] for c in a.candidates()], ["T2"])
        with self.assertRaises(Hold): a.complete(x, "sha")                          # старый fence
    def test_stop_queue(self):
        make_env()
        from nox.orch.taskadmin import TaskAdmin; from nox.common import Hold
        a = TaskAdmin(); a.add("T1", "r1"); a.stop_queue()
        with self.assertRaises(Hold): a.claim("T1", "r1", "w")
    def test_stale_lock_release(self):
        make_env()
        from nox.orch.taskadmin import TaskAdmin
        a = TaskAdmin(); a.add("T1", "r1"); a.claim("T1", "r1", "w"); self.assertEqual(a.release_stale(ttl=-1), 1)
    def test_admit_card_via_vendor(self):
        make_env()
        from nox.orch.taskadmin import TaskAdmin; from nox.common import Hold
        a = TaskAdmin(); sha = "b" * 64
        a.admit_card({"task_id": "X1", "revision": sha, "handler": "sha256_bytes", "criteria_sha256": sha})
        with self.assertRaises(ValueError): a.admit_card({"task_id": "X1", "revision": sha, "handler": "rm", "criteria_sha256": sha})
    def test_resource_ladder(self):
        make_env()
        from nox.orch.resource_gate import Metrics, Ladder, GIB
        L = Ladder(1)
        big = Metrics(64*GIB, 32*GIB, 500*GIB, 60, 900, False)
        self.assertEqual([L.update(big) for _ in range(5)], [3, 6, 10, 15, 15])     # рост по одной ступени
        self.assertEqual(L.update(Metrics(64*GIB, 32*GIB, 500*GIB, 60, 900, True)), 1)  # чат первым -> вниз сразу
        self.assertEqual(L.update(Metrics(2*GIB, 32*GIB, 500*GIB, 60, 900, False)), 0)  # нет RAM -> 0
        self.assertEqual(L.update(Metrics(64*GIB, 32*GIB, 500*GIB, 95, 900, False)), 0)  # перегрев
    def test_classifier_selftest_zero_false_auto(self):
        from nox.orch.blocker_classifier import selftest; self.assertTrue(selftest())
    def test_auto_resolver_only_technical(self):
        make_env()
        from nox.orch.auto_resolver import resolve; from nox.orch.blocker_classifier import Blocker
        r = resolve(Blocker("нужен API key для оплаты подписки"))
        self.assertEqual(r.status, "OWNER_QUEUED")
        r = resolve(Blocker("pytest failed: AssertionError"), {"task_id": "T1"}, executor=lambda s: 0)
        self.assertEqual(r.status, "PLANNED_REFERENCE_ONLY")                          # reference-only: executor не вызван
        r = resolve(Blocker("ModuleNotFoundError: No module named 'numpy'", source_pinned=True))
        self.assertEqual(r.status, "OWNER_QUEUED")                                    # нет в pkg_allow -> HOLD владельцу
    def test_staticcheck(self):
        from nox.orch.staticcheck import check_source as c
        self.assertEqual(c("def f(a):\n    return a\n"), [])
        self.assertTrue(c("def f():\n    pass\n")); self.assertTrue(c("import os\nos.system('x')"))
        self.assertTrue(c("from nox.safety import stop\n")); self.assertTrue(c("def f(:\n"))
    def test_cascade_bringup_order_and_rollback(self):
        d, _ = make_env(); (d / "EXEC_ENABLED_BY_OWNER").write_text("x")
        from nox.orch import cascade
        started, stopped = [], []
        L = [cascade.Layer("cascade", ("nox_cascade",), lambda: True), cascade.Layer("body", ("nox_body",), lambda: True),
             cascade.Layer("brain", ("nox_brain",), lambda: False)]
        r = cascade.ordered_bringup(L, lambda s: started.append(s) or 0, lambda s: stopped.append(s) or 0)
        self.assertEqual(started, ["nox_body", "nox_brain"]); self.assertEqual(stopped, ["nox_brain", "nox_body"]); self.assertFalse(r.ok)
    def test_boot_refonly(self):
        make_env()
        from nox.orch import boot; from nox.common import Hold
        with self.assertRaises(Hold): boot.start([], lambda s: 0, lambda s: 0)
    def test_heal_rollback_and_retry(self):
        make_env()
        from nox.heal import rollback, retry
        rollback.record_green("g1"); rollback.record_green("g2")
        p = rollback.rollback_plan("g2", {"err": 0.5}, {"err": ("<=", 0.1)}); self.assertEqual(p["to"], "g1")
        self.assertEqual(rollback.rollback_plan("g2", {}, {"err": ("<=", 0.1)})["action"], "ROLLBACK_PLAN")   # нет метрики = нарушение
        n = {"i": 0}
        def b(): n["i"] += 1; return n["i"] >= 2, "log"
        self.assertEqual(retry.run(b, sleep=lambda s: None)["status"], "OK")
        self.assertEqual(retry.run(lambda: (False, "x"), sleep=lambda s: None)["status"], "HOLD_REPORT_OWNER")
    def test_model_absorb_rules(self):
        from nox.models.absorb import ModelSpec, download_plan, Registry, evict_plan
        self.assertEqual(download_plan(ModelSpec("m", "o/m", "", "apache-2.0", tier="HOT"))["status"], "HOLD_NO_PINNED_REVISION")
        self.assertEqual(download_plan(ModelSpec("m", "o/m", "a"*40, "flux-dev-non-commercial", tier="HOT"))["status"], "OWNER_LICENSE")
        p = download_plan(ModelSpec("m", "o/m", "a"*40, "mit", tier="WARM")); self.assertEqual(p["argv"][:2], ["huggingface-cli", "download"])
        r = Registry(); r.add(ModelSpec("h", "o/h", "a"*40, "mit", 10, "HOT", last_used=1)); self.assertFalse(evict_plan(r, 5)[0]["delete_weights"])
    def test_memory(self):
        make_env()
        from nox.memory.long import LongMemory; from nox.memory.working import WorkingMemory; from nox.memory.task import TaskMemory
        from nox.common import Hold
        l, w = LongMemory(), WorkingMemory()
        w.put("k", "v", source="doc", verified=True); w.put("u", "x", source="", verified=False)
        self.assertEqual(w.consolidate(l), 0)                                             # без приёмки COMBANK в LONG не идёт (EVO-C03-10)
        from nox.safety import journal; w.accept("k", journal.combank_receipt("T", "принято", "e" * 64, "judge"))
        self.assertEqual(w.consolidate(l), 1); self.assertIsNone(l.get("u"))
        with self.assertRaises(Hold): w.put("s", "password = 'abcdefghijklmnop'")
        t = TaskMemory("T1"); t.note("a", "b"); self.assertTrue(t.close("ok").endswith("T1.json"))
if __name__ == "__main__": unittest.main()
