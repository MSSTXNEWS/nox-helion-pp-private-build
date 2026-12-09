"""WAVE-7: S03 = одна память, LONG/WORKING/TASK = views; один writer, append-only, идентичный readback, консолидация только по приёмке COMBANK (EVO-C03-01/10). TL1."""
import sqlite3, unittest
from _env import make_env
from nox.common import Hold
from nox.memory.s03 import S03, LongView, WorkingView, TaskView
from nox.memory.long import LongMemory
from nox.memory.working import WorkingMemory
from nox.memory.task import TaskMemory
from nox.safety import journal


class One(unittest.TestCase):
    def setUp(self): self.d, self.key = make_env(); self.s = S03.open()
    def test_three_views_one_db_one_file(self):
        l, w, t = LongMemory(), WorkingMemory(), TaskMemory("T1"); self.assertTrue(l.s03 is w.s03 is t.s03 is self.s)
        l.put("a", "1", "doc"); w.put("b", "2"); t.note("k", "v"); self.assertEqual((self.s.count("LONG"), self.s.count("WORKING"), self.s.count("TASK")), (1, 1, 1))
        self.assertEqual([p.name for p in self.d.glob("*.sqlite")], ["s03.sqlite"])                       # второй БД нет
        self.assertTrue(isinstance(l, LongView) and isinstance(w, WorkingView) and isinstance(t, TaskView))
    def test_single_writer_and_append_only(self):
        n0 = self.s.writes; LongMemory().put("a", "1", "doc"); self.assertEqual(self.s.writes, n0 + 1)     # любая запись идёт через S03._write
        for q in ("UPDATE records SET value='x'", "DELETE FROM records"):
            with self.assertRaisesRegex(sqlite3.DatabaseError, "S03_APPEND_ONLY"): self.s.db.execute(q)
        self.assertTrue(self.s.integrity()["ok"])
    def test_readback_mismatch_detected(self):
        orig = self.s.db
        class Evil:
            def __getattr__(s, n): return getattr(orig, n)
            def execute(s, q, a=()):
                cur = orig.execute(q, a)
                if q.startswith("SELECT") and "WHERE id=?" in q:
                    class C:
                        def fetchone(c): r = list(cur.fetchone()); r[4] = "ПОДМЕНА"; return tuple(r)
                    return C()
                return cur
        self.s.db = Evil()
        try:
            with self.assertRaisesRegex(Hold, "S03_READBACK_MISMATCH"): LongMemory().put("a", "1", "doc")
        finally: self.s.db = orig
    def test_secrets_blocked_at_single_writer(self):
        for f in (lambda: LongMemory().put("k", "ghp_" + "a" * 36, "doc"), lambda: WorkingMemory().put("k", "password = 'abcdefghijklmnop'"), lambda: TaskMemory("T").note("k", "ghp_" + "b" * 36)):
            with self.assertRaises(Hold): f()
    def test_long_versions_and_source(self):
        l = LongMemory(); l.put("k", "v1", "doc"); l.put("k", "v2", "doc"); h = l.history("k"); self.assertEqual((l.get("k")["value"], len(h), h[1][3]), ("v2", 2, h[0][0]))
        with self.assertRaisesRegex(Hold, "NEEDS_SOURCE"): l.put("k", "v", "")
    def test_working_bounds_persist_and_evict_is_not_delete(self):
        w = WorkingMemory(max_items=2, session="S1"); w.put("a", "1"); w.put("b", "2"); w.put("c", "3"); self.assertIsNone(w.get("a")); self.assertEqual(w.get("c"), "3")
        self.assertEqual(self.s.count("WORKING"), 3)                                                       # запись «a» физически осталась; вытеснена CTRL-записью
        w2 = WorkingMemory(max_items=2, session="S1"); self.assertEqual(sorted(w2._d), ["b", "c"])         # восстановление после рестарта
        self.assertEqual(WorkingMemory(session="OTHER")._d.keys(), {}.keys())                              # сессии изолированы
        p = WorkingMemory(max_items=1); p.put("x", "1", pin=True)
        with self.assertRaises(Hold): p.put("y", "2", pin=True)
    def test_consolidation_requires_combank_acceptance(self):
        l, w = LongMemory(), WorkingMemory(); w.put("ok", "факт", source="doc", verified=True); w.put("unver", "y", source="doc"); w.put("nosrc", "x", verified=True)
        self.assertEqual((w.consolidate(l), w.pending_acceptance()), (0, ["ok"]))
        with self.assertRaisesRegex(Hold, "NOT_COMBANK_RECEIPT"): w.accept("ok", {"kind": "X", "hash": "h", "fields": {}})
        forged = {"kind": "COMBANK", "hash": "f" * 64, "fields": {"verifier": "judge", "evidence_sha": "e" * 64}}
        with self.assertRaisesRegex(Hold, "NOT_IN_JOURNAL"): w.accept("ok", forged)                        # подделанная квитанция
        same = journal.combank_receipt("T", "x", "e" * 64, "nox")
        with self.assertRaisesRegex(Hold, "AUTHOR_IS_VERIFIER"): w.accept("ok", same)                      # автор != проверяющий
        w.accept("ok", journal.combank_receipt("T", "ok", "e" * 64, "judge")); self.assertEqual(w.consolidate(l), 1); self.assertIsNone(l.get("unver")); self.assertIsNone(l.get("nosrc")); self.assertEqual(w.pending_acceptance(), [])
        self.assertEqual(w.consolidate(l), 1)                                                              # повтор идемпотентен по смыслу: новая версия того же факта
        other = LongView(S03(self.d / "other.sqlite"))
        with self.assertRaisesRegex(Hold, "ANOTHER_MEMORY"): w.consolidate(other)                          # чужая память = конкурирующая система
        with self.assertRaisesRegex(Hold, "UNKNOWN_KEY"): w.accept("ghost", journal.combank_receipt("T", "x", "e" * 64, "judge"))
    def test_task_close_archive_and_reload(self):
        t = TaskMemory("T9"); t.note("a", "b", n=1); p = t.close("ok"); self.assertTrue(p.endswith("T9.json")); self.assertEqual(TaskMemory("T9").items[0]["n"], 1)
        self.assertEqual(self.s.latest("CTRL", "TASK_CLOSED", "T9")["value"], "ok")
    def test_integrity_detects_tamper(self):
        LongMemory().put("a", "1", "doc"); self.s.db.execute("DROP TRIGGER no_update"); self.s.db.execute("UPDATE records SET value='x' WHERE view='LONG'"); self.assertFalse(self.s.integrity()["ok"])
if __name__ == "__main__": unittest.main()
