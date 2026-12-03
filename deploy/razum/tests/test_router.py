import os, sys, json, tempfile, threading, unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
ROOT = tempfile.mkdtemp(); os.environ["NOX_ROOT"] = ROOT; os.environ["NOX_TOPOLOGY"] = ROOT + "/none.json"
for k in [k for k in os.environ if k.startswith(("NOX_PORT_ROUTER", "NOX_ROUTER_URL"))]: os.environ.pop(k)
import router, smart_chat

def serve(reply):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_POST(self):
            self.rfile.read(int(self.headers.get("Content-Length", 0)))
            b = json.dumps({"choices": [{"message": {"content": reply}}]}).encode()
            self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    s = HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=s.serve_forever, daemon=True).start(); return s

class T(unittest.TestCase):
    def test_no_model_fallback(self):
        os.environ.pop("NOX_ROUTER_URL", None)
        self.assertFalse(router.available()); self.assertIsNone(router.route("привет"))
        self.assertIn(smart_chat.depth("привет"), (0, 1, 2))
    def test_model(self):
        s = serve('{"route": "Глубоко"}'); os.environ["NOX_ROUTER_URL"] = f"http://127.0.0.1:{s.server_port}"
        self.addCleanup(os.environ.pop, "NOX_ROUTER_URL", None)
        r = router.route("спроектируй систему"); self.assertEqual((r["depth"], r["route"]), (2, "Глубоко"))
    def test_garbage(self):
        s = serve('что-то левое'); os.environ["NOX_ROUTER_URL"] = f"http://127.0.0.1:{s.server_port}"
        self.addCleanup(os.environ.pop, "NOX_ROUTER_URL", None)
        self.assertIsNone(router.route("x"))
if __name__ == "__main__": unittest.main()
