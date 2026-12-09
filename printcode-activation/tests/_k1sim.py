"""Симулятор K1 для сборочных тестов В КЛОНЕ (не нативное доказательство): локальный OpenAI-совместимый сервер на 127.0.0.1 с детерминированными ответами."""
import json, re, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SERVED = {n: "srv-" + n for n in ("builder-a", "builder-b", "builder-c", "builder-d", "builder-e", "verifier", "forge", "reflector",
                                  "advisor-a", "advisor-b", "auditor", "scout", "judge")}

def reply(served: str, prompt: str) -> str:
    if served in ("srv-advisor-a", "srv-advisor-b", "srv-auditor", "srv-scout", "srv-judge"):
        return json.dumps({"claims": [{"claim": "Ответ X корректен", "source": "doc:canon" if served != "srv-advisor-b" else "none", "confidence": 0.8}], "summary": "от " + served})
    m = re.search(r"Импорт модуля: from (\S+) import", prompt)
    if m:                                                   # тесты (BUILD-B)
        mod = m.group(1)
        return f"```python\nimport unittest\nimport {mod} as m\n\nclass T(unittest.TestCase):\n    def test_run_positive(self):\n        self.assertEqual(m.run({{'q': 1}}), 'OK')\n\n    def test_run_negative(self):\n        self.assertEqual(m.run({{}}), 'UNKNOWN')\n```"
    if "Верни полный код файла" in prompt:                  # модуль (forge)
        return "```python\ndef run(req):\n    if not req:\n        return 'UNKNOWN'\n    return 'OK'\n```"
    return "```python\ndef add(a, b):\n    return a + b\n```"

class Sim:
    def __init__(self):
        sim = self
        self.calls = []
        class H(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path.endswith("/models"):
                    body = json.dumps({"data": [{"id": v} for v in SERVED.values()]}).encode()
                elif self.path.endswith("/health"):
                    body = b'{"ok":true}'
                else:
                    self.send_response(404); self.end_headers(); return
                self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(body)
            def do_POST(self):
                n = int(self.headers.get("Content-Length", 0)); d = json.loads(self.rfile.read(n))
                sim.calls.append(d["model"])
                text = reply(d["model"], d["messages"][0]["content"])
                body = json.dumps({"choices": [{"message": {"content": text}}], "usage": {"total_tokens": 50}}).encode()
                self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(body)
            def log_message(self, *a): pass
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.port = self.srv.server_address[1]
        self.t = threading.Thread(target=self.srv.serve_forever, daemon=True); self.t.start()
    def close(self):
        self.srv.shutdown(); self.srv.server_close()

def make_cfg(port: int, state_dir) -> dict:
    return {"repo_root": str(state_dir / "repo"), "backend": {"base_url": f"http://127.0.0.1:{port}/v1", "model_map": dict(SERVED), "timeout_s": 20},
            "models": [{"name": n, "repo": "org/" + n, "revision": "a" * 40, "license": "apache-2.0", "vram_gb": 4, "tier": "HOT"}
                       for n in __import__("nox.orch.wiring", fromlist=["x"]).required_model_names(core_only=True)],
            "layers": {"body": {"services": ["svc_body"], "health": f"http://127.0.0.1:{port}/health"},
                       "brain": {"services": ["svc_brain"], "health": f"http://127.0.0.1:{port}/health"},
                       "cascade": {"services": ["nox_council"], "health": f"http://127.0.0.1:{port}/health"}},
            "council": {"host": "127.0.0.1", "port": 8792}, "pool_interval_s": 0.05}
