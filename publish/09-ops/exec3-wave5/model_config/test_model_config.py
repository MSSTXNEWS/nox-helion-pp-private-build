from contextlib import contextmanager
import http.server
import json
import os
from pathlib import Path
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

from model_config import prepare, install_candidate_http_guard

BODY = "http://127.0.0.1:8104"


class ModelConfigTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        self.root = base / "candidate"
        self.root.mkdir(mode=0o700)
        self.source = base / "nox_topology.json"
        self.config = {"body_url": BODY, "body": {"status": "up", "via": "direct",
                       "kind": "resident", "url": BODY, "model": "SHOULD NOT COPY",
                       "secret": "SHOULD NOT COPY"}, "advisors": {"other": "SHOULD NOT COPY"},
                       "by_role": {"route": "SHOULD NOT COPY"}}

    def p(self, origin=BODY):
        self.source.write_text(json.dumps(self.config))
        return prepare(self.root, self.source, approved_origin=origin)

    def test_only_allowlisted_resident_body_written(self):
        env = self.p()
        saved = Path(env["NOX_TOPOLOGY"])
        self.assertEqual(saved.stat().st_mode & 0o777, 0o600)
        self.assertNotIn("SHOULD NOT COPY", saved.read_text())
        self.assertEqual(env["NOX_BODY_URL"], BODY)
        self.assertEqual(env["NOX_SENIORS"], "")
        self.assertEqual(env["NOX_COUNCIL_LOCAL"], "")
        self.assertEqual(json.loads(saved.read_text())["body"]["via"], "direct")
        with self.assertRaises(FileExistsError):
            self.p()

    def test_rejects_rewrites_uncertain_residency_and_other_origins(self):
        for bad in ("http://127.0.0.2:8104", "http://127.0.0.1:8105", "http://localhost:8104",
                    BODY + "/x", BODY + "?x", "http://user@127.0.0.1:8104"):
            original = self.config["body"]["url"]
            self.config["body"]["url"] = bad
            with self.assertRaises(ValueError):
                self.p()
            self.config["body"]["url"] = original
        for key, bad in (("via","swap"), ("status","down"), ("kind","swap")):
            old = self.config["body"][key]
            self.config["body"][key] = bad
            with self.assertRaises(ValueError):
                self.p()
            self.config["body"][key] = old

    def test_does_not_write_outside_candidate_or_follow_symlinks(self):
        os.symlink(self.source.parent, self.root / "state")
        with self.assertRaises(ValueError):
            self.p()
        self.source.unlink()
        hidden = self.source.parent / "other.json"
        hidden.write_text(json.dumps(self.config))
        self.source.symlink_to(hidden)
        with self.assertRaises(ValueError):
            prepare(self.root, self.source, approved_origin=BODY)

    def test_transport_is_pinned_and_does_not_follow_redirect(self):
        calls = []
        class Stub(http.server.BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass
            def do_POST(self):
                calls.append(self.path)
                self.send_response(307)
                self.send_header("Location", "/unexpected")
                self.end_headers()
        old = urllib.request._opener
        self.addCleanup(urllib.request.install_opener, old)
        with http.server.HTTPServer(("127.0.0.1", 0), Stub) as server:
            t = threading.Thread(target=server.serve_forever)
            t.start()
            base = f"http://127.0.0.1:{server.server_port}"
            try:
                install_candidate_http_guard(base)
                with self.assertRaises(urllib.error.URLError):
                    urllib.request.urlopen(base+"/v1/chat/completions", timeout=1)
                with self.assertRaises(urllib.error.URLError):
                    urllib.request.urlopen(BODY+"/v1/chat/completions", b"{}", timeout=1)
                with self.assertRaises(urllib.error.HTTPError) as fail:
                    urllib.request.urlopen(base+"/v1/chat/completions", b"{}", timeout=1)
                self.assertEqual(fail.exception.code, 307)
                fail.exception.close()
                self.assertEqual(calls, ["/v1/chat/completions"])
            finally:
                server.shutdown()
                t.join()
