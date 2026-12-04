#!/usr/bin/env python3
"""Локальный сервер для проверки РЕЗОНАНСА. Только 127.0.0.1, ничего не пишет.
  python3 tools/replay-server.py                       → статика репо на :8099 (+ /api/turn = replay фикстур)
  python3 tools/replay-server.py --proxy http://127.0.0.1:8081   → /api/* проксируется на РЕАЛЬНЫЙ мозг staging, статика — из этой ветки
Так новый фронт (web-live-redesign) проверяется на настоящем мозге, не трогая web-live и :8080."""
import argparse, http.server, json, os, time, urllib.request, glob
ap = argparse.ArgumentParser(); ap.add_argument('--port', type=int, default=8099); ap.add_argument('--proxy'); a = ap.parse_args()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FX = sorted(glob.glob(os.path.join(ROOT, 'tests', 'fixtures', '*.ndjson')))
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s, *x, **k): super().__init__(*x, directory=ROOT, **k)
    def do_POST(s):
        n = int(s.headers.get('Content-Length') or 0); body = s.rfile.read(n) if n else b''
        if a.proxy and s.path.startswith('/api/'):
            rq = urllib.request.Request(a.proxy + s.path, body, {k: v for k, v in s.headers.items() if k.lower() in ('content-type', 'authorization', 'cookie')})
            try:
                with urllib.request.urlopen(rq, timeout=600) as r:
                    s.send_response(r.status); s.send_header('Content-Type', r.headers.get('Content-Type', 'application/x-ndjson')); s.end_headers()
                    while True:
                        c = r.readline()
                        if not c: break
                        s.wfile.write(c); s.wfile.flush()
            except Exception as e: s.send_error(502, str(e))
            return
        if s.path.startswith('/api/turn'):
            s.send_response(200); s.send_header('Content-Type', 'application/x-ndjson'); s.end_headers()
            for line in open(FX[0] if FX else os.devnull):
                s.wfile.write(line.encode()); s.wfile.flush(); time.sleep(.01)
            return
        s.send_error(404)
print(f'http://127.0.0.1:{a.port}/  proxy={a.proxy or "replay"}'); http.server.ThreadingHTTPServer(('127.0.0.1', a.port), H).serve_forever()
