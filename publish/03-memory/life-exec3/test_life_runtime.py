import sqlite3
import unittest
from life_runtime import Conflict, Life, memory_context

class TestLife(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.life = Life(self.db, "nox")
    def test_owner_pause_survives_reopen(self):
        self.life.owner_config(0, mode="full", paused=True)
        second = Life(self.db, "nox")
        self.assertEqual(second.projection()["status"], "owner_paused")
        self.assertEqual(second.projection()["agent_id"], "nox")
        with self.assertRaises(Conflict): Life(self.db, "another")
    def test_quiet_not_pause_and_stage_order(self):
        self.life.owner_config(0, mode="full", paused=False)
        p = self.life.projection(stages=("memory", "constitution"), quiet=True)
        self.assertEqual((p["status"], p["notification_policy"]), ("stage_pending", "muted"))
        self.assertEqual((p["verified_stages"], p["next_stage"]), (["memory"], "self"))
        self.assertIsNone(p["last_owner_chat"])
    def test_receipt_idempotency_and_stale_version(self):
        first = self.life.receipt("evt1", "verified_action", "test1")
        self.assertFalse(first["duplicate"])
        self.assertTrue(self.life.receipt("evt1", "verified_action", "test1")["duplicate"])
        with self.assertRaises(Conflict): self.life.receipt("evt1", "verified_action", "test2")
        with self.assertRaises(Conflict): self.life.owner_config(0, mode="off", paused=False)
        self.assertEqual(self.life.snapshot()["snapshot_version"], 1)
    def test_memory_permission_fail_closed(self):
        fact = {"permission": "read", "value": "private", "ref": "memory:1"}
        for kw in ({}, {"fresh": True}, {"fresh": True, "check_permission": lambda _: False},
                   {"fresh": False, "check_permission": lambda _: True}):
            self.assertIsNone(memory_context(fact, **kw)["value"])
            self.assertIsNone(memory_context(fact, **kw)["ref"])
        self.assertEqual(memory_context(fact, fresh=True, check_permission=lambda _: True)["status"], "OK")

if __name__ == "__main__":
    unittest.main()
