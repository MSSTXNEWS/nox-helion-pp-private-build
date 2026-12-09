"""WAVE-4: оркестрация (IMP-ORCH-001/002/003/004/013/015) и память (IMP-MEM-001/003/009/015). Сборочная проверка в клоне (TL1)."""
import threading, time, unittest
from _env import make_env


class Durable(unittest.TestCase):
    def setUp(self): self.d, self.key = make_env()
    def test_resume_skips_done_steps(self):
        from nox.orch.durable import Checkpointer
        c = Checkpointer(); calls = []
        def s1(ctx): calls.append("s1"); return {"a": 1}
        def s2(ctx): calls.append("s2"); raise RuntimeError("crash")
        with self.assertRaises(RuntimeError): c.run_steps("T-1", "r1", [("s1", s1), ("s2", s2)])
        self.assertEqual(c.resume_point("T-1", "r1"), 1)
        def s2b(ctx): calls.append("s2b"); return {"b": ctx["s1"]["a"] + 1}
        c2 = Checkpointer()                                    # «рестарт»: новый объект, тот же файл
        out = c2.run_steps("T-1", "r1", [("s1", s1), ("s2", s2b)])
        self.assertEqual(calls, ["s1", "s2", "s2b"]); self.assertEqual(out["s2"], {"b": 2})
    def test_idempotent_save_and_secret_refused(self):
        from nox.orch.durable import Checkpointer
        from nox.common import Hold
        c = Checkpointer(); self.assertTrue(c.save("T", "r", 0, "s", {"x": 1}, "k1")); self.assertFalse(c.save("T", "r", 1, "s", {"x": 1}, "k1"))
        with self.assertRaises(Hold): c.save("T", "r", 2, "s", {"t": "ghp_" + "a" * 36})
    def test_drain_on_stop_after_step_saved(self):
        from nox.orch.durable import Checkpointer, DrainControl, Drained
        c = Checkpointer(); dc = DrainControl(); ran = []
        def s1(ctx): ran.append(1); dc.request_drain("test"); return 1
        def s2(ctx): ran.append(2); return 2
        with self.assertRaises(Drained): c.run_steps("T", "r", [("a", s1), ("b", s2)], drain=dc)
        self.assertEqual(ran, [1]); self.assertEqual(c.resume_point("T", "r"), 1)       # шаг 1 сохранён, шаг 2 не начат
    def test_stop_file_triggers_drain_failclosed(self):
        from nox.orch.durable import DrainControl
        dc = DrainControl(); self.assertFalse(dc.should_drain())
        (self.d / "STOP").write_text("x"); self.assertTrue(DrainControl().should_drain())
    def test_idem_key_stable_and_distinct(self):
        from nox.orch.durable import idem_key
        self.assertEqual(idem_key("a", "r", "s", {"x": 1}), idem_key("a", "r", "s", {"x": 1})); self.assertNotEqual(idem_key("a", "r", "s"), idem_key("a", "r2", "s"))


class NodePolicy(unittest.TestCase):
    def test_run_timeout(self):
        from nox.orch.nodepolicy import run_with_timeout, TimeoutPolicy, NodeTimeout
        def slow(ctx):
            while not ctx.cancel.is_set(): ctx.progress(); time.sleep(0.01)
        with self.assertRaises(NodeTimeout) as e: run_with_timeout(slow, TimeoutPolicy(run_timeout=0.15, idle_timeout=5))
        self.assertIn("RUN", str(e.exception))
    def test_idle_timeout_and_progress_resets(self):
        from nox.orch.nodepolicy import run_with_timeout, TimeoutPolicy, NodeTimeout
        def silent(ctx):
            while not ctx.cancel.is_set(): time.sleep(0.01)
        with self.assertRaises(NodeTimeout) as e: run_with_timeout(silent, TimeoutPolicy(run_timeout=5, idle_timeout=0.1))
        self.assertIn("IDLE", str(e.exception))
        def streaming(ctx):
            for _ in range(8): time.sleep(0.03); ctx.progress()
            return "done"
        self.assertEqual(run_with_timeout(streaming, TimeoutPolicy(run_timeout=10, idle_timeout=1.0)), "done")
    def test_exception_propagates(self):
        from nox.orch.nodepolicy import run_with_timeout
        with self.assertRaises(ValueError): run_with_timeout(lambda c: (_ for _ in ()).throw(ValueError("x")))
    def test_saga_compensates_in_reverse_then_hold(self):
        from nox.orch.nodepolicy import run_saga, SagaStep
        order = []
        def bad(): raise RuntimeError("boom")
        r = run_saga([SagaStep("a", lambda: order.append("do-a") or 1, lambda x: order.append("undo-a")),
                      SagaStep("b", lambda: order.append("do-b") or 2, lambda x: order.append("undo-b")),
                      SagaStep("c", bad, None, retries=2)])
        self.assertEqual(r.status, "COMPENSATED_HOLD"); self.assertEqual(order, ["do-a", "do-b", "undo-b", "undo-a"]); self.assertEqual(r.failed_step, "c")
    def test_saga_compensation_failure_not_swallowed(self):
        from nox.orch.nodepolicy import run_saga, SagaStep
        def undo_bad(x): raise OSError("disk")
        r = run_saga([SagaStep("a", lambda: 1, undo_bad), SagaStep("b", lambda: (_ for _ in ()).throw(RuntimeError("x")))])
        self.assertEqual(r.status, "COMPENSATION_FAILED_HOLD"); self.assertTrue(r.compensation_errors)
    def test_saga_ok(self):
        from nox.orch.nodepolicy import run_saga, SagaStep
        self.assertEqual(run_saga([SagaStep("a", lambda: 1)]).status, "OK")


class ClaimNext(unittest.TestCase):
    def setUp(self): self.d, self.key = make_env()
    def test_claims_best_by_value_over_effort_and_dag(self):
        from nox.orch.taskadmin import TaskAdmin; from nox.orch.claim import claim_next
        a = TaskAdmin(); a.add("T-1", "r1", 5, 1); a.add("T-2", "r1", 10, 1, deps="T-1"); a.add("T-3", "r1", 2, 1)
        x = claim_next(a, "w01"); self.assertEqual(x.task_id, "T-1")       # T-2 заблокирован зависимостью
        y = claim_next(a, "w02"); self.assertEqual(y.task_id, "T-3"); self.assertIsNone(claim_next(a, "w03"))
    def test_parallel_claims_no_duplicates(self):
        from nox.orch.taskadmin import TaskAdmin; from nox.orch.claim import claim_next
        a = TaskAdmin(); a.add_many([(f"T-{i}", "r", 1, 1, "") for i in range(20)])
        got = []; lk = threading.Lock()
        def w(n):
            adm = TaskAdmin()
            while True:
                x = claim_next(adm, f"w{n:02d}")
                if x is None: break
                with lk: got.append(x.task_id)
        ts = [threading.Thread(target=w, args=(i,)) for i in range(5)]; [t.start() for t in ts]; [t.join() for t in ts]
        self.assertEqual(len(got), 20); self.assertEqual(len(set(got)), 20)
    def test_stop_refuses(self):
        from nox.orch.taskadmin import TaskAdmin; from nox.orch.claim import claim_next; from nox.common import Hold
        a = TaskAdmin(); a.add("T-1", "r"); (self.d / "STOP").write_text("x")
        with self.assertRaises(Hold): claim_next(a, "w01")
    def test_fences_differ(self):
        from nox.orch.taskadmin import TaskAdmin; from nox.orch.claim import claim_next
        a = TaskAdmin(); a.add_many([("T-1", "r", 1, 1, ""), ("T-2", "r", 1, 1, "")])
        self.assertNotEqual(claim_next(a, "w01").fence, claim_next(a, "w02").fence)


class BiTemporal(unittest.TestCase):
    def setUp(self): self.d, self.key = make_env()
    def test_as_of_valid_and_known_time(self):
        from nox.memory.bitemporal import BiTemporalMemory
        m = BiTemporalMemory()
        m.assert_fact("host.gpu", "A100", "doc:1", valid_from=100, rec_time=1000)
        m.assert_fact("host.gpu", "H100", "doc:2", valid_from=200, rec_time=2000)
        self.assertEqual(m.as_of("host.gpu", valid_at=150)["value"], "A100")
        self.assertEqual(m.as_of("host.gpu", valid_at=250)["value"], "H100")
        self.assertEqual(m.as_of("host.gpu", valid_at=250, known_at=1500)["value"], "A100")    # на 1500 мы ещё не знали про H100
    def test_soft_forget_keeps_history_and_survives_restart(self):
        from nox.memory.bitemporal import BiTemporalMemory
        m = BiTemporalMemory(); fid = m.assert_fact("k", "v", "src", valid_from=1)
        m.forget(fid, "ошибочный факт"); self.assertIsNone(BiTemporalMemory().get("k"))     # новый объект = рестарт
        h = BiTemporalMemory().history("k"); self.assertEqual(len(h), 1); self.assertTrue(h[0]["invalidated"])
        m.restore(fid, "вернули"); self.assertEqual(BiTemporalMemory().get("k")["value"], "v")
    def test_append_only_triggers(self):
        import sqlite3
        from nox.memory.bitemporal import BiTemporalMemory
        m = BiTemporalMemory(); m.assert_fact("k", "v", "s", valid_from=1)
        with self.assertRaises(sqlite3.DatabaseError): m.db.execute("DELETE FROM bt")
        with self.assertRaises(sqlite3.DatabaseError): m.db.execute("UPDATE bt SET value='x'")
    def test_requires_source_secret_and_interval(self):
        from nox.memory.bitemporal import BiTemporalMemory; from nox.common import Hold
        m = BiTemporalMemory()
        with self.assertRaises(Hold): m.assert_fact("k", "v", "")
        with self.assertRaises(Hold): m.assert_fact("k", "ghp_" + "b" * 36, "s")
        with self.assertRaises(Hold): m.assert_fact("k", "v", "s", valid_from=10, valid_to=5)
        with self.assertRaises(Hold): m.forget(999, "x")
    def test_newer_record_wins_on_overlap(self):
        from nox.memory.bitemporal import BiTemporalMemory
        m = BiTemporalMemory(); m.assert_fact("k", "old", "s", valid_from=1, rec_time=10); m.assert_fact("k", "new", "s", valid_from=1, rec_time=20)
        self.assertEqual(m.as_of("k", valid_at=5)["value"], "new")


class VaultTests(unittest.TestCase):
    def setUp(self): self.d, self.key = make_env()
    def test_revisions_immutable_and_latest_wins(self):
        from nox.memory.vault import Vault
        v = Vault(); v.write("note-1", "первая"); r = v.write("note-1", "вторая"); self.assertEqual(r["rev"], 2)
        self.assertEqual(v.read("note-1")["body"], "вторая"); self.assertTrue((v.root / "notes" / "note-1.r1.md").exists())
    def test_invalidate_not_delete(self):
        from nox.memory.vault import Vault
        v = Vault(); v.write("n", "текст"); v.invalidate("n", "устарело")
        self.assertIsNone(v.read("n")); self.assertEqual(v.read("n", include_invalid=True)["status"], "invalidated"); self.assertEqual(len(list((v.root / "notes").glob("n.r*.md"))), 2)
    def test_path_escape_secret_and_tamper(self):
        from nox.memory.vault import Vault; from nox.common import Hold
        v = Vault()
        for bad in ("../x", "a/b", ""): 
            with self.assertRaises(Hold): v.write(bad, "x")
        with self.assertRaises(Hold): v.write("s", "api_key = 'abcdefghijklmnopqrstuv'")
        v.write("t", "честный текст"); p = v.root / "notes" / "t.r1.md"; p.write_text(p.read_text().replace("честный", "подмена"))
        with self.assertRaises(Hold): v.read("t")
    def test_symlinked_note_escape_refused(self):
        import os, tempfile
        from nox.memory.vault import Vault; from nox.common import Hold
        v = Vault(); out = os.path.join(tempfile.mkdtemp(), "o.md"); from nox.common import sha256_text; open(out, "w").write("---\nid: evil\nrev: 1\nstatus: active\nsha: " + sha256_text("секрет снаружи") + "\n---\nсекрет снаружи\n")
        os.symlink(out, v.root / "notes" / "evil.r1.md")
        with self.assertRaises(Hold): v.read("evil")
    def test_reindex_derived_from_files(self):
        from nox.memory.vault import Vault
        v = Vault(); v.write("a", "альфа"); v.write("b", "бета"); v.invalidate("b", "x"); self.assertEqual(v.reindex(), {"a": "альфа"})


class HybridTests(unittest.TestCase):
    DOCS = {"d1": "консилиум советников и судья", "d2": "лестница доверия TL0 TL8", "d3": "память факты источники", "d4": "судья верификация судьи"}
    def test_bm25_only_is_honest(self):
        from nox.memory.hybrid import HybridSearch
        r = HybridSearch(self.DOCS).search("судья")
        self.assertEqual(r.mode, "bm25_only"); self.assertIn("vector_unavailable", r.degraded); self.assertIn(r.hits[0]["id"], ("d1", "d4"))
    def test_hybrid_with_vector_and_rerank(self):
        from nox.memory.hybrid import HybridSearch
        class V:
            def search(self, q, k): return [("d3", 0.9), ("d2", 0.5)]
        class R:
            def rerank(self, q, ids): return [(i, 1.0 / (n + 1)) for n, i in enumerate(sorted(ids))]
        r = HybridSearch(self.DOCS, V(), R()).search("судья память")
        self.assertEqual(r.mode, "hybrid+rerank"); self.assertEqual(r.degraded, [])
    def test_acl_revoke_applies_before_and_after_rerank(self):
        from nox.memory.hybrid import HybridSearch
        class V:
            def search(self, q, k): return [("d1", 0.9)]
        class R:
            def rerank(self, q, ids): return [("d1", 9.0)] + [(i, 1.0) for i in ids]      # реранкер пытается вернуть отозванный
        r = HybridSearch(self.DOCS, V(), R(), acl=lambda i: i != "d1").search("судья")
        self.assertNotIn("d1", [h["id"] for h in r.hits])
    def test_acl_revoke_without_reranker(self):
        from nox.memory.hybrid import HybridSearch
        class V:
            def search(self, q, k): return [("d1", 0.9), ("d4", 0.8)]
        r = HybridSearch(self.DOCS, V(), None, acl=lambda i: i not in ("d1", "d4")).search("судья")
        self.assertEqual(r.hits, [])
    def test_vector_failure_degrades_not_crashes(self):
        from nox.memory.hybrid import HybridSearch
        class V:
            def search(self, q, k): raise TimeoutError()
        r = HybridSearch(self.DOCS, V()).search("судья"); self.assertTrue(any(x.startswith("vector_error") for x in r.degraded)); self.assertTrue(r.hits)
    def test_no_match_empty(self):
        from nox.memory.hybrid import HybridSearch
        self.assertEqual(HybridSearch(self.DOCS).search("квазар").hits, [])


if __name__ == "__main__": unittest.main()
