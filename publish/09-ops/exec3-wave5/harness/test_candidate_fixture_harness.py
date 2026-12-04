from contextlib import contextmanager
import hashlib
import http.server
import json
from pathlib import Path
import re
import tempfile
import threading
import unittest

from candidate_fixture_harness import execute

REV = "a" * 40
SYNTHETIC_HANDLER = r"""
import hashlib, http.server, json, os, urllib.request
_OWNER_GUARD = json.loads(os.environ["NOX_OWNER_KEYRING"])
assert os.path.exists(os.environ["NOX_TOPOLOGY"])
class H(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        token = self.headers.get("Authorization", "").removeprefix("Bearer ")
        if hashlib.sha256(token.encode()).hexdigest() != _OWNER_GUARD[0]["sha256"]:
            self.send_error(401)
            return
        req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        assert req["stream"] is True and req["depth"] == 0
        data = json.dumps({"q": req["q"], "stream": True}).encode()
        model_request = urllib.request.Request(os.environ["NOX_BODY_URL"] + "/v1/chat/completions",
                                               data=data, method="POST")
        with urllib.request.urlopen(model_request, timeout=1) as r:
            text = json.load(r)["answer"]
        self.send_response(200)
        self.send_header("Content-Type","application/x-ndjson")
        self.end_headers()
        for event in ({"t":"delta", "text":text}, {"t":"done", "status":"ok", "final":text}):
            self.wfile.write(json.dumps(event).encode() + b"\n")
"""


@contextmanager
def model():
    received = []

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_POST(self):
            assert self.path == "/v1/chat/completions"
            obj = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            assert obj.get("stream") is True
            req = obj["q"]
            received.append(req)
            nonce = re.search(r"[0-9]{6}", req).group()
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps({"answer": nonce}).encode())

    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), H) as service:
        thread = threading.Thread(target=lambda: service.serve_forever(poll_interval=0.01), daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{service.server_port}", received
        finally:
            service.shutdown()
            thread.join(timeout=1)


class HarnessTest(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        self.source = self.root / "razum_service.py"
        self.report = self.root / "pins.json"
        self.topology = self.root / "nox_topology.json"

    def prepare(self, origin, source=SYNTHETIC_HANDLER):
        self.source.write_text(source)
        sha = hashlib.sha256(self.source.read_bytes()).hexdigest()
        self.report.write_text(json.dumps({"revision": REV, "files": {"razum_service.py": sha}}))
        self.topology.write_text(json.dumps({"body": {"url": origin, "status": "up",
                                                      "via": "direct", "kind": "resident"}}))
        return sha

    def execute(self, origin, sha):
        return execute(self.root, self.report, REV, sha, self.topology, origin, turn_timeout=2)

    def test_exact_nonce_real_loopback_and_model_scope(self):
        with model() as (origin, calls):
            result = self.execute(origin, self.prepare(origin))
        self.assertEqual(result["fixture_runtime"], "PASS", result)
        self.assertEqual(result["live_candidate"], "NOT_RUN")
        self.assertEqual(result["source_revision"], REV)
        self.assertEqual(len(calls), 1)
        self.assertNotIn(calls[0], repr(result))
        self.assertEqual({p.name for p in self.root.iterdir()}, {"pins.json", "razum_service.py", "nox_topology.json"})

    def test_refusal_with_nonce_fails(self):
        with model() as (origin, calls):
            src = SYNTHETIC_HANDLER.replace('text = json.load(r)["answer"]',
                                            'text = "Echo: " + json.load(r)["answer"]')
            result = self.execute(origin, self.prepare(origin, src))
        self.assertEqual(result["reason"], "nonce_mismatch")
        self.assertEqual(len(calls), 1)

    def test_missing_dependency_no_model_calls(self):
        with model() as (origin, calls):
            result = self.execute(origin, self.prepare(origin, "import missing_nox_test_dependency\n"))
        self.assertEqual(result["reason"], "missing_candidate_dependency")
        self.assertEqual(calls, [])

    def test_wrong_hash_and_unsupported_topology_no_model_calls(self):
        with model() as (origin, calls):
            sha = self.prepare(origin)
            self.source.write_text(SYNTHETIC_HANDLER + "\n# mutation")
            self.assertEqual(self.execute(origin, sha)["reason"], "candidate_file_hash_mismatch")
            sha = self.prepare(origin)
            self.topology.write_text(json.dumps({"body": {"url": origin, "status": "up",
                                                             "via": "swap", "kind": "resident"}}))
            self.assertEqual(self.execute(origin, sha)["reason"], "unsupported_or_missing_fixture_model")
        self.assertEqual(calls, [])


if __name__ == "__main__":
    unittest.main()
