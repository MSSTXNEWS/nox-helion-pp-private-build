#!/usr/bin/env python3
"""/v7/lexicon API поверх lexicon.sqlite (EL-17). Два способа:
  1) handle(method, path, query, body) -> (status, obj) — монтируется в любой существующий сервер;
  2) отдельный сервер: lexicon_api.py serve [--port 18220] (127.0.0.1 only; порт :8115 занят переводчиком Hy-MT3, поэтому по умолчанию 18220).
Маршруты: GET /v7/lexicon (сводка) | GET /v7/lexicon/lookup?term=&lang= | GET /v7/lexicon/bias?lang= | GET /v7/lexicon/glossary?lang=
          POST /v7/lexicon/preprocess {text,lang} | POST /v7/lexicon/entries {term,lang,spoken?,stress?,gender?,glossary_tgt?,weight?}
STOP: запись (POST entries) fail-closed при STOP; чтение не блокируется.
"""
import json, os, pathlib, sys, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import lexicon_core as L

ROOT = L.ROOT
STOPS = ["/run/nox/STOP", str(ROOT / "STOP"), str(ROOT / "channel/STOP")]


def handle(method, path, query=None, body=None):
    q = query or {}; c = L.connect()
    try:
        if method == "GET" and path == "/v7/lexicon":
            return 200, {"ok": True, "db": str(L.DB), **L.stats(c), "langs": ["ru", "es", "en"], "bias_limit_tokens": L.BIAS_TOKENS}
        if method == "GET" and path == "/v7/lexicon/lookup":
            r = L.lookup(c, q.get("term", ""), q.get("lang", "")); return (200, {"ok": True, "entry": r}) if r else (404, {"ok": False, "error": "not_found"})
        if method == "GET" and path == "/v7/lexicon/bias":
            if q.get("lang") not in ("ru", "es", "en"): return 400, {"ok": False, "error": "lang"}
            return 200, {"ok": True, **L.bias_prompt(c, q["lang"])}
        if method == "GET" and path == "/v7/lexicon/glossary":
            if q.get("lang") not in ("ru", "es", "en"): return 400, {"ok": False, "error": "lang"}
            return 200, {"ok": True, "pairs": L.glossary(c, q["lang"])}
        if method == "POST" and path == "/v7/lexicon/preprocess":
            b = body or {}
            if not isinstance(b.get("text"), str): return 400, {"ok": False, "error": "text"}
            return 200, {"ok": True, "text": L.preprocess(b["text"], b.get("lang", "auto"), c)}
        if method == "POST" and path == "/v7/lexicon/entries":
            if any(os.path.lexists(s) for s in STOPS): return 423, {"ok": False, "error": "STOP"}
            b = body or {}; L.add(c, **{k: b[k] for k in ("term", "lang", "spoken", "stress", "gender", "glossary_tgt", "weight") if k in b}, source="api")
            return 200, {"ok": True}
        return 404, {"ok": False, "error": "no_route"}
    except (ValueError, TypeError, KeyError) as e:
        return 400, {"ok": False, "error": str(e)[:120]}
    finally:
        c.close()


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def _go(self, method):
        u = urllib.parse.urlparse(self.path); q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}; b = None
        if method == "POST":
            n = int(self.headers.get("Content-Length") or 0)
            if n > 1 << 20: return self._send(413, {"ok": False, "error": "too_big"})
            try: b = json.loads(self.rfile.read(n) or b"{}")
            except ValueError: return self._send(400, {"ok": False, "error": "json"})
        self._send(*handle(method, u.path, q, b))

    def _send(self, st, obj):
        d = json.dumps(obj, ensure_ascii=False).encode(); self.send_response(st)
        self.send_header("Content-Type", "application/json; charset=utf-8"); self.send_header("Content-Length", str(len(d))); self.end_headers(); self.wfile.write(d)

    def do_GET(self): self._go("GET")
    def do_POST(self): self._go("POST")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["serve"]:
        port = int(a[a.index("--port") + 1]) if "--port" in a else int(os.environ.get("NOX_LEXICON_PORT", "18220"))
        ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
    sys.exit("usage: serve [--port N]")
