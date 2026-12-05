"""NOX PC share v2 = v1 + проверка копии: GET /backups/<имя>?sha256=1 -> {"name","size","sha256"} (считает ПК). Остальное как v1:
GET /<путь> из ..\MODELS (Range), GET /backups/ (список), PUT /backups/<имя> (без подпапок, без перезаписи). Слушает ТОЛЬКО 127.0.0.1:8765.
Запуск владельцем вместо nox_pc_share.py (в PCLINK_START.cmd заменить имя файла) — по желанию; без v2 сервер удаляет вес только при verified HF-источнике."""
import os, re, sys, json, hashlib
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import unquote, urlparse, parse_qs
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..'))
MODELS = os.path.join(ROOT, 'MODELS'); BACKUPS = os.path.join(ROOT, 'BACKUPS'); os.makedirs(BACKUPS, exist_ok=True)
NAME = re.compile(r'^[A-Za-z0-9._-]{1,120}$')
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, code, body=b'', ctype='application/json'):
        self.send_response(code); self.send_header('Content-Type', ctype); self.send_header('Content-Length', str(len(body))); self.end_headers()
        if self.command != 'HEAD': self.wfile.write(body)
    def do_HEAD(self): self.do_GET()
    def do_GET(self):
        u = urlparse(self.path); path = unquote(u.path)
        if path.rstrip('/') == '/backups':
            return self._send(200, json.dumps([{'name': n, 'size': os.path.getsize(os.path.join(BACKUPS, n))} for n in sorted(os.listdir(BACKUPS))]).encode())
        m = re.match(r'^/backups/([^/]+)$', path)
        if m and NAME.match(m.group(1)) and 'sha256' in parse_qs(u.query):
            f = os.path.join(BACKUPS, m.group(1))
            if not os.path.isfile(f): return self._send(404, b'{"error":"not found"}')
            h = hashlib.sha256()
            with open(f, 'rb') as fh:
                for b in iter(lambda: fh.read(8 << 20), b''): h.update(b)
            return self._send(200, json.dumps({'name': m.group(1), 'size': os.path.getsize(f), 'sha256': h.hexdigest()}).encode())
        full = os.path.abspath(os.path.join(MODELS, path.lstrip('/')))
        if not (full == MODELS or full.startswith(MODELS + os.sep)): return self._send(403, b'{"error":"forbidden"}')
        if os.path.isdir(full): return self._send(200, json.dumps([{'name': n} for n in sorted(os.listdir(full))]).encode())
        if not os.path.isfile(full): return self._send(404, b'{"error":"not found"}')
        self.send_response(200); self.send_header('Content-Length', str(os.path.getsize(full))); self.end_headers()
        with open(full, 'rb') as f:
            for b in iter(lambda: f.read(1 << 20), b''): self.wfile.write(b)
    def do_PUT(self):
        m = re.match(r'^/backups/([^/]+)$', unquote(self.path.split('?')[0]))
        if not m or not NAME.match(m.group(1)): return self._send(403, b'{"error":"only /backups/<name> allowed"}')
        dest = os.path.join(BACKUPS, m.group(1))
        if os.path.exists(dest): return self._send(409, b'{"error":"exists"}')
        left = int(self.headers.get('Content-Length', '0')); tmp = dest + '.part'
        with open(tmp, 'wb') as f:
            while left > 0:
                b = self.rfile.read(min(1 << 20, left))
                if not b: break
                f.write(b); left -= len(b)
        if left: os.remove(tmp); return self._send(400, b'{"error":"short body"}')
        os.replace(tmp, dest); self._send(201, json.dumps({'ok': True, 'name': m.group(1), 'size': os.path.getsize(dest)}).encode())
if __name__ == '__main__':
    print('NOX share v2: 127.0.0.1:8765  MODELS=%s  BACKUPS=%s' % (MODELS, BACKUPS)); sys.stdout.flush()
    ThreadingHTTPServer(('127.0.0.1', 8765), H).serve_forever()
