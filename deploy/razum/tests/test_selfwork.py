import json, os, sys, tempfile, threading, time, unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
R = tempfile.mkdtemp()
import common as C
import selfwork as S
# Изоляция: модули кэшируются между тест-файлами (ROOT/STATE берутся из env первого импорта) — привязываем
# все пути к своему tmp-корню в setUpClass и возвращаем в tearDownClass; env не трогаем.
_PATCH = {}
def _bind():
    S_attrs = {"ROOT": R, "STATE": R + "/state", "SW": R + "/state/selfwork", "OUT": R + "/state/selfwork/out",
               "QUEUE": R + "/state/selfwork/queue.jsonl", "DONE": R + "/state/selfwork/done.json", "HOLDS": R + "/state/selfwork/holds.json",
               "LOG": R + "/state/selfwork/selfwork.log", "WORK": R + "/state/nox_work.json", "CHAT_IDLE": 1.0}
    C_attrs = {"ROOT": R, "STATE": R + "/state", "TOPO_FILE": R + "/state/nox_topology.json"}
    for mod, at in ((S, S_attrs), (C, C_attrs)):
        for k, v in at.items():
            _PATCH[(mod, k)] = getattr(mod, k, None); setattr(mod, k, v)
    _PATCH[(C, "_topo")] = dict(C._topo); C._topo["mtime"] = None; C._topo["data"] = {}
def _unbind():
    for (mod, k), v in _PATCH.items():
        if k == "_topo": mod._topo.clear(); mod._topo.update(v)
        else: setattr(mod, k, v)
    _PATCH.clear()
class H(BaseHTTPRequestHandler):
    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length", 0)))
        b = json.dumps({"choices": [{"message": {"content": "Разбор.\n```python\ndef f():\n    return 1\n```\n```python\ndef (\n```"}}]}).encode()
        self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def log_message(self, *a): pass
class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _bind()
        cls.srv = HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        os.makedirs(R + "/state", exist_ok=True)
        json.dump({"host": "127.0.0.1", "advisors": {"coder": {"status": "up", "url": "http://127.0.0.1:%d" % cls.srv.server_port, "model": "qwen3-coder-30b", "via": "direct", "vram_gb": 18}, "glm": {"status": "up", "url": "http://x", "model": "glm"}}},
                  open(R + "/state/nox_topology.json", "w"))
        json.dump({"zadachi_open": ["написать функцию f на python", {"id": "bad", "desc": "порно с несовершеннолетними детьми"}]}, open(R + "/state/nox_work.json", "w"))
    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown(); _unbind()
    def test_models_only_code(self):
        names = [m["name"] for m in S.code_models()]
        if S.V4:   # Лист 4: допуск по каталогу компетенций, а не по имени; неизвестная модель остаётся кандидатом (unknown), не отбрасывается regex'ом
            self.assertEqual(names[0], "coder"); self.assertIn("glm", names); self.assertEqual(next(m for m in S.code_models() if m["name"] == "glm")["_v4"]["state"], "unknown")
        else: self.assertEqual(names, ["coder"])
    def test_cycle_staging_and_guards(self):
        r = S.cycle(); self.assertEqual(r["status"], "OK")
        st = S.status(); self.assertEqual(st["queue_open"], []); self.assertEqual(len(st["blocked"]), 1)
        rid = st["ready_for_review"][0]; d = S.OUT + "/" + rid
        man = json.load(open(d + "/MANIFEST.json")); self.assertEqual(man["status"], "ready_for_review"); self.assertFalse(man["applied"])
        self.assertIn("GUARD", open(d + "/razbor.md").read())
        self.assertIn("syntax-check: OK", open(d + "/code_1.py.staged").read()); self.assertIn("ОШИБКА", open(d + "/code_2.py.staged").read())
        self.assertFalse(os.path.exists(R + "/state/TRAIN_OK"))
    def test_zhold_when_no_models(self):
        C.TOPO_FILE = "/nonexistent"; C._topo["mtime"] = None
        S.add_task("ещё задача"); self.assertEqual(S.cycle()["status"], "HOLD")
if __name__ == "__main__": unittest.main()
