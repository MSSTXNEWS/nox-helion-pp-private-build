import json, os, pathlib, sys, tempfile, unittest, importlib, subprocess
K = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(K / "ops/api"))

class T(unittest.TestCase):
    def test_ro(self):
        root = tempfile.mkdtemp(); os.environ["NOX_ROOT"] = root
        import nox_v7_readonly as V; importlib.reload(V)
        self.assertEqual(V.handle("GET", "/x"), None); self.assertEqual(V.handle("POST", "/v7/stop/status")[0], 405)
        s = V.handle("GET", "/v7/stop/status?x=1")[1]; self.assertEqual(s["status"], "RUNNING")
        open(root + "/STOP", "w").close(); before = sorted(os.listdir(root))
        s = V.handle("GET", "/v7/stop/status")[1]; self.assertEqual(s["status"], "STOPPED"); self.assertEqual(sorted(os.listdir(root)), before)  # не создаёт/не удаляет
        self.assertEqual(V.handle("GET", "/v7/market/catalog")[1]["why"], "no_source")
        os.makedirs(root + "/state/market"); open(root + "/state/market/catalog.json", "w").write('{"items":[1]}')
        c = V.handle("GET", "/v7/market/catalog/")[1]; self.assertEqual(c["data"], {"items": [1]}); self.assertEqual(len(c["sha256"]), 64)
        self.assertEqual(V.handle("GET", "/v7/scope/status")[1]["status"], "HOLD")
        self.assertEqual(V.moderation_status(lambda u: 200)["status"], "ON"); self.assertEqual(V.moderation_status(lambda u: None)["status"], "DEGRADED")
        self.assertEqual(V.handle("GET", "/v7/moderation/status")[1]["guards"], {"guard_8120": None, "guard_8121": None})
    def test_patch(self):
        import make_server_patch as M
        http = "import json\nclass H(BaseHTTPRequestHandler):\n    def do_GET(self):\n        p = self.path\n        self.send_response(200)\n"
        k, new = M.build(http); self.assertEqual(k, "http.server"); compile(new, "x", "exec")
        k, new = M.build("from fastapi import FastAPI\napp = FastAPI(title='x')\n@app.get('/a')\ndef a(): return 1\n"); self.assertEqual(k, "fastapi"); compile(new, "x", "exec")
        self.assertEqual(M.build("from flask import Flask\napp = Flask(__name__)\n")[0], "flask")
        self.assertEqual(M.build("import aiohttp\n")[0], None)
        # реальная проверка http.server: патченый сервер отдаёт /v7/stop/status и прежний маршрут
        import threading, urllib.request
        from http.server import HTTPServer, BaseHTTPRequestHandler
        src = "from http.server import BaseHTTPRequestHandler\nclass H(BaseHTTPRequestHandler):\n    def do_GET(self):\n        b = b'old'\n        self.send_response(200); self.send_header('Content-Length', '3'); self.end_headers(); self.wfile.write(b)\n    def log_message(self, *a): pass\n"
        ns = {}; exec(compile(M.build(src)[1], "srv", "exec"), ns)
        sys.path.insert(0, str(K / "ops/api")); srv = HTTPServer(("127.0.0.1", 0), ns["H"]); threading.Thread(target=srv.serve_forever, daemon=True).start()
        b = lambda p: urllib.request.urlopen("http://127.0.0.1:%d%s" % (srv.server_port, p)).read()
        self.assertEqual(b("/old"), b"old"); self.assertEqual(json.loads(b("/v7/stop/status"))["status"] in ("RUNNING", "STOPPED"), True)
if __name__ == "__main__": unittest.main(verbosity=1)
