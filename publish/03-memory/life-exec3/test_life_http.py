import io
import json
from pathlib import Path
import sqlite3
import unittest

from life_http import PATH, _snapshot, respond, route
from life_runtime import Life

TOKEN = "fixture_" + "abcdefgh" * 4
ENV = {"NOX_LIFE_STATUS_ROUTE": "1", "NOX_LIFE_STATUS_TOKEN": TOKEN}
AUTH = "Bearer " + TOKEN

class TestLifeHTTP(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.life = Life(self.db, "private-fixture-id")
    def request(self, method="GET", peer="127.0.0.1", auth=AUTH, env=ENV, path=PATH):
        return route(path, method, peer, auth, env, "/fixture", read_state=lambda p: _snapshot(self.db))
    def test_baseline_and_closed_auth(self):
        self.assertIsNone(self.request(env={}))
        self.assertIsNone(self.request(env={"NOX_LIFE_STATUS_ROUTE": "1", "NOX_LIFE_STATUS_TOKEN": "short"}))
        self.assertIsNone(self.request(path="/health"))
        for peer, auth in (("192.0.2.1", AUTH), ("127.0.0.1", ""), ("::1", "Bearer incorrect")):
            self.assertEqual(self.request(peer=peer, auth=auth), ({"error": "not found"}, 404))
    def test_truthful_projection_and_immutability(self):
        self.assertEqual(self.request(auth=AUTH)[0]["status"], "off")
        self.life.owner_config(0, mode="full", paused=False)
        body, code = self.request(peer="::1")
        self.assertEqual(code, 200)
        self.assertEqual(body["status"], "runtime_unverified")
        self.assertEqual(body["verified_stages"], [])
        self.assertIsNone(body["last_owner_chat"])
        self.assertNotIn("private-fixture-id", json.dumps(body))
        self.assertEqual(self.request(method="POST")[1], 405)
        self.assertEqual(self.life.snapshot()["snapshot_version"], 1)
        self.life.owner_config(1, mode="full", paused=True)
        self.assertEqual(self.request()[0]["status"], "owner_paused")
    def test_unavailable_never_creates_store_or_leaks_path(self):
        body, code = route(PATH,"GET","127.0.0.1",AUTH,ENV,"/dev/null")
        self.assertEqual((code, body["status"], body["reason"]), (503, "HOLD", "snapshot_unavailable"))
        self.assertNotIn("/dev/null", json.dumps(body))
    def test_wire_no_store(self):
        class Writer:
            def __init__(self): self.headers={}; self.wfile=io.BytesIO()
            def send_response(self,status): self.status=status
            def send_header(self,k,v): self.headers[k]=v
            def end_headers(self): pass
        out=Writer(); respond(out, self.request())
        self.assertEqual((out.status,out.headers["Cache-Control"]),(200,"no-store"))
        self.assertEqual(json.loads(out.wfile.getvalue())["status"],"off")

if __name__ == "__main__":
    unittest.main()
