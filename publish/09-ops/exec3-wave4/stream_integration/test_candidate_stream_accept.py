from contextlib import contextmanager
from email.message import Message
import hashlib
import http.server
import json
import secrets
from pathlib import Path
import tempfile
import threading
import unittest

from candidate_stream_accept import (CandidateRuntime, CHALLENGE, ExpectedIdentity, HEADERS,
                                     proof_key, run, with_candidate_proof)

REV = "a" * 40
BEARER = "b" * 34
KEY = bytes(range(32))


@contextmanager
def endpoint(source, mode):
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_POST(self):
            req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            assert self.path == "/chat" and req["stream"] is True
            self.send_response(200)
            self.send_header("Content-Type", "application/x-ndjson")
            if mode == "echo":
                self.send_header(HEADERS[0], REV)
                self.send_header(HEADERS[1], hashlib.sha256(source.read_bytes()).hexdigest())
                self.send_header(HEADERS[2], self.headers[CHALLENGE])
            if mode == "duplicate":
                self.send_header(HEADERS[0], REV)
            self.end_headers()
            self.wfile.write(b'{"t":"delta","text":"fixture"}\n'
                             b'{"t":"done","status":"ok","final":"fixture"}\n')

    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler) as srv:
        if mode not in ("legacy", "echo"):
            rev = "c" * 40 if mode == "wrong_revision" else REV
            key = b"x" * 32 if mode == "wrong_key" else KEY
            bearer = "w" * 34 if mode == "wrong_bearer" else BEARER
            runtime = CandidateRuntime.from_file(rev, source, srv.server_port, key)
            if mode == "wrong_runtime":
                runtime = CandidateRuntime(rev, "f" * 64, srv.server_port, key)
            srv.RequestHandlerClass = with_candidate_proof(Handler, runtime, bearer)
        t = threading.Thread(target=lambda: srv.serve_forever(poll_interval=0.01), daemon=True)
        t.start()
        try:
            yield srv.server_port
        finally:
            srv.shutdown()
            t.join(timeout=1)


class CandidateTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.source = Path(directory.name) / "razum_service.py"
        self.source.write_bytes(b"fixture candidate code\n")
        self.digest = hashlib.sha256(self.source.read_bytes()).hexdigest()

    def check(self, port):
        return run(port, REV, self.digest, self.source, KEY, bearer=BEARER)

    def test_isolated_signed_candidate_only_pass(self):
        with endpoint(self.source, "valid") as port:
            report = self.check(port)
        self.assertEqual(report["candidate_runtime"], "PASS")
        self.assertEqual(report["revision"], REV)
        self.assertGreaterEqual(report["first_ms"], 0)
        self.assertNotIn(BEARER, repr(report))

    def test_legacy_or_forged_wrong_or_duplicate_marker_fails(self):
        for mode in ("legacy", "echo", "wrong_key", "wrong_revision", "wrong_runtime",
                     "wrong_bearer", "duplicate"):
            with self.subTest(mode=mode), endpoint(self.source, mode) as port:
                self.assertEqual(self.check(port)["reason"], "candidate_identity_not_verified")

    def test_port_pin_or_missing_bearer_stop_before_network(self):
        def unreachable(*args, **kwargs):
            self.fail("misconfigured check must not send any request")
        for port, rev, digest, bearer, reason in (
                (8790, REV, self.digest, BEARER, "explicit_isolated_port_required"),
                (18780, REV, self.digest, BEARER, "explicit_isolated_port_required"),
                (30000, "main", self.digest, BEARER, "invalid_release_pins"),
                (30000, REV, "0" * 64, BEARER, "candidate_source_hash_mismatch"),
                (30000, REV, self.digest, None, "candidate_bearer_unavailable")):
            with self.subTest(reason=reason):
                result = run(port, rev, digest, self.source, KEY, bearer=bearer, run_probe=unreachable)
                self.assertEqual(result, {"candidate_runtime": "NOT_RUN", "reason": reason})

    def test_proof_bound_to_fresh_challenge_and_port(self):
        x = CandidateRuntime.from_file(REV, self.source, 30000, KEY)
        challenge = secrets.token_hex(32)
        request = Message()
        request[CHALLENGE] = challenge
        response = Message()
        for key, value in x.signed_headers(request).items():
            response[key] = value
        self.assertTrue(ExpectedIdentity(x, challenge).verifies(response))
        self.assertFalse(ExpectedIdentity(x, secrets.token_hex(32)).verifies(response))
        y = CandidateRuntime.from_file(REV, self.source, 30001, KEY)
        self.assertFalse(ExpectedIdentity(y, challenge).verifies(response))
        request[CHALLENGE] = challenge
        self.assertEqual(x.signed_headers(request), {})

    def test_private_proof_key_file_no_symlinks_or_loose_perms(self):
        p = self.source.parent / "key"
        p.write_text(KEY.hex() + "\n")
        p.chmod(0o644)
        with self.assertRaises(ValueError):
            proof_key(p)
        p.chmod(0o600)
        self.assertEqual(proof_key(p), KEY)
        q = self.source.parent / "link"
        q.symlink_to(p)
        with self.assertRaises(OSError):
            proof_key(q)


if __name__ == "__main__":
    unittest.main()
