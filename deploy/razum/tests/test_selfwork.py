import json, os, sys, tempfile, threading, time, unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
R = tempfile.mkdtemp(); os.environ["NOX_ROOT"] = R; os.environ["NOX_CHAT_IDLE"] = "1"
import selfwork as S
class H(BaseHTTPRequestHandler):
    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length", 0)))
        b = json.dumps({"choices": [{"message": {"content": "Разбор.\n```python\ndef f():\n    return 1\n```\n```python\ndef (\n```"}}]}).encode()
        self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def log_message(self, *a): pass
class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        os.makedirs(R + "/state", exist_ok=True)
        json.dump({"host": "127.0.0.1", "advisors": {"coder": {"status": "up", "url": "http://127.0.0.1:%d" % cls.srv.server_port, "model": "qwen3-coder-30b", "via": "direct", "vram_gb": 18}, "glm": {"status": "up", "url": "http://x", "model": "glm"}}},
                  open(R + "/state/nox_topology.json", "w"))
        json.dump({"zadachi_open": ["написать функцию f на python", {"id": "bad", "desc": "порно с несовершеннолетними детьми"}]}, open(R + "/state/nox_work.json", "w"))
    def test_models_only_code(self):
        self.assertEqual([m["name"] for m in S.code_models()], ["coder"])
    def test_cycle_staging_and_guards(self):
        r = S.cycle(); self.assertEqual(r["status"], "OK")
        st = S.status(); self.assertEqual(st["queue_open"], []); self.assertEqual(len(st["blocked"]), 1)
        rid = st["ready_for_review"][0]; d = S.OUT + "/" + rid
        man = json.load(open(d + "/MANIFEST.json")); self.assertEqual(man["status"], "ready_for_review"); self.assertFalse(man["applied"])
        self.assertIn("GUARD", open(d + "/razbor.md").read())
        self.assertIn("syntax-check: OK", open(d + "/code_1.py.staged").read()); self.assertIn("ОШИБКА", open(d + "/code_2.py.staged").read())
        self.assertFalse(os.path.exists(R + "/state/TRAIN_OK"))
    def test_zhold_when_no_models(self):
        os.environ["NOX_TOPOLOGY"] = "/nonexistent"; import common; common.TOPO_FILE = "/nonexistent"; common._topo["mtime"] = None
        S.add_task("ещё задача"); self.assertEqual(S.cycle()["status"], "HOLD")
if __name__ == "__main__": unittest.main()
