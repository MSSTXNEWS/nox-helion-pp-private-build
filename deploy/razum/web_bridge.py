# -*- coding: utf-8 -*-
"""Тонкий адаптер веба -> разум. Веб дергает POST /api/turn {message|q, session?} -> ответ разума (NOX_RAZUM_URL/chat).
Порт: env NOX_WEB_PORT (деф. 8780), хост NOX_WEB_HOST (деф. 127.0.0.1), разум: NOX_RAZUM_URL (деф. http://127.0.0.1:8790).
Разум недоступен -> 503 {final:null, path:'HOLD:razum-down'}; ничего не выдумываем. source='web' (рефлекс/Guard строже)."""
import json, os, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

RAZUM = os.environ.get("NOX_RAZUM_URL", "http://127.0.0.1:" + os.environ.get("NOX_RAZUM_PORT", "8790")).rstrip("/")
def turn(payload, timeout=600):
    q = payload.get("message") or payload.get("q") or payload.get("text") or ""
    body = json.dumps({"q": q, "source": payload.get("source", "web"), "depth": payload.get("depth"), "session": payload.get("session")}).encode()   # NOX_STYLE_P1
    try:
        req = urllib.request.Request(RAZUM + "/chat", data=body, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.load(r)
    except Exception:
        return {"final": None, "reply": None, "path": "HOLD:razum-down"}, 503
    d["reply"] = d.get("final")
    d["session"] = payload.get("session")
    return d, 200

class H(BaseHTTPRequestHandler):
    def _j(self, o, code=200):
        b = json.dumps(o, ensure_ascii=False).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path.startswith("/health"): return self._j({"ok": True, "razum": RAZUM})
        self._j({"error": "not found"}, 404)
    def do_POST(self):
        if self.path.split("?")[0] != "/api/turn": return self._j({"error": "not found"}, 404)
        try:
            n = int(self.headers.get("Content-Length") or 0)
            p = json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            return self._j({"error": "bad json"}, 400)
        d, c = turn(p)
        self._j(d, c)

if __name__ == "__main__":
    ThreadingHTTPServer((os.environ.get("NOX_WEB_HOST", "127.0.0.1"), int(os.environ.get("NOX_WEB_PORT", "8780"))), H).serve_forever()
