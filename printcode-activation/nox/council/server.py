"""Эндпоинт /council (SSE) + колонка советников. Готовность: TL2 (K1: реальный запуск за supervisor, health /council/health).

Только 127.0.0.1 (net_allow), stdlib http.server, лимиты тела/длины, без CORS-«*». serve() закрыт refonly (reference-only):
в этом пакете сервер НЕ запускается. make_app() — чистая функция (путь -> поток событий), тестируется без сети.
GET /council?q=...   -> text/event-stream (AG-UI события)
GET /council/health  -> 200 {"ok":true}
GET /council/columns -> JSON список советников (для UI-колонки)
"""
from __future__ import annotations
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
from ..common import Hold
from ..safety import refonly
from . import events as E
from .council import Council

def make_app(council: Council):
    def app(path: str):
        u = urlparse(path); qs = parse_qs(u.query)
        if u.path == "/council/health":
            return 200, "application/json", [json.dumps({"ok": True}).encode()]
        if u.path == "/council/columns":
            return 200, "application/json", [json.dumps(council.columns({}), ensure_ascii=False).encode()]
        if u.path == "/council":
            q = (qs.get("q") or [""])[0]
            if not q.strip():
                return 400, "application/json", [b'{"error":"q required"}']
            return 200, "text/event-stream", (E.sse(e) for e in council.deliberate(q))
        return 404, "application/json", [b'{"error":"not found"}']
    return app

def serve(council: Council, host: str = "127.0.0.1", port: int = 8791):
    refonly.require_exec_permission("council.serve")
    if host not in ("127.0.0.1", "localhost", "::1"):
        raise Hold("COUNCIL_BIND_LOCAL_ONLY")
    app = make_app(council)
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            code, ctype, body = app(self.path)
            self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Cache-Control", "no-store")
            if ctype == "text/event-stream": self.send_header("X-Accel-Buffering", "no")
            self.end_headers()
            for chunk in body:
                self.wfile.write(chunk); self.wfile.flush()
        def log_message(self, *a): pass
    ThreadingHTTPServer((host, port), H).serve_forever()
