import hashlib
import unittest
from concurrent.futures import ThreadPoolExecutor
from email.message import Message
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier

from nox_owner_guard import OwnerGuard, required_scope
from nox_world_board import WorldBoard, Conflict

def record(token, scope, principal="owner"):
    return {"sha256": hashlib.sha256(token.encode()).hexdigest(), "scope": scope, "principal": principal}

def bearer(token):
    m = Message()
    m["Authorization"] = "Bearer " + token
    return m

class GuardTest(unittest.TestCase):
    def setUp(self):
        self.read = "r"*32
        self.write = "w"*32
        self.admin = "a"*32
        self.now = 12.0
        self.guard = OwnerGuard([record(self.read, "read"), record(self.write, "write"),
                                 record(self.admin, "admin", "ops")], 2, lambda: self.now)

    def test_scopes_and_boundaries(self):
        self.assertEqual(self.guard.verify(Message(), "read"), 401)
        self.assertEqual(self.guard.verify(bearer("x"*32), "read"), 401)
        m = bearer(self.admin)
        m["Authorization"] = "Bearer " + self.admin
        self.assertEqual(self.guard.verify(m, "admin"), 401)
        self.assertEqual(self.guard.verify(bearer(self.read), required_scope("POST", "/memory/add")), 403)
        self.assertEqual(self.guard.verify(bearer(self.write), required_scope("POST", "/memory/sleep")), 403)
        self.assertEqual(self.guard.verify(bearer(self.write), required_scope("GET", "/memory/recall")), 200)
        self.assertEqual(self.guard.verify(bearer(self.admin), "admin"), 200)

    def test_quota_and_rotation(self):
        self.assertEqual(self.guard.verify(bearer(self.read), "read"), 200)
        self.assertEqual(self.guard.verify(bearer(self.write), "write"), 200)
        self.assertEqual(self.guard.verify(bearer(self.read), "read"), 429)
        self.assertEqual(self.guard.verify(bearer(self.admin), "read"), 200)
        self.now += 60
        self.assertEqual(self.guard.verify(bearer(self.write), "write"), 200)
        rotation = OwnerGuard([record(self.write, "write")])
        self.assertEqual(rotation.verify(bearer(self.read), "read"), 401)
        self.assertEqual(rotation.verify(bearer(self.write), "write"), 200)

    def test_malformed_config_refuses_start(self):
        for config in ([], {}, [record(self.admin, "root")],
                       [record(self.admin, "admin"), record(self.admin, "read")]):
            with self.subTest(config=config), self.assertRaises(ValueError):
                OwnerGuard(config)

class BoardTest(unittest.TestCase):
    def setUp(self):
        self.dir = TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.path = Path(self.dir.name) / "board.sqlite3"
        self.board = WorldBoard(self.path)

    def test_persistence_and_revision_conflict(self):
        self.assertEqual(self.board.read(), {"revision": 0, "items": []})
        valid = {"revision": 0, "items": [{"id": "test1", "label": "Киев"}]}
        committed = self.board.update(valid)
        self.assertEqual(committed, WorldBoard(self.path).read())
        self.assertEqual(committed["revision"], 1)
        with self.assertRaises(Conflict):
            self.board.update(valid)

    def test_concurrent_update_one_wins(self):
        self.board.read()
        ready = Barrier(2)
        def transact(k):
            ready.wait(timeout=2)
            try:
                self.board.update({"revision": 0, "items": [{"id": str(k)}]})
                return "ok"
            except Conflict:
                return "conflict"
        with ThreadPoolExecutor(2) as pool:
            self.assertCountEqual(pool.map(transact, range(2)), ["ok", "conflict"])

    def test_bad_ids_and_size(self):
        for value in ({"revision": True, "items": []}, {"revision": 0, "items": [{"id": "same"}, {"id": "same"}]},
                      {"revision": 0, "items": [{"id": "large", "label": "x"*131072}]},
                      {"revision": 0, "items": [{"id": "nan", "label": float("nan")}]}):
            with self.subTest(revision=value["revision"]), self.assertRaises(ValueError):
                self.board.update(value)
        self.assertEqual(self.board.read()["revision"], 0)

if __name__ == "__main__":
    unittest.main()
