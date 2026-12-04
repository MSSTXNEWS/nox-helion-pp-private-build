#!/bin/bash
set -eu
cd /workspace/nox
umask 077
mkdir -p state ops
receipt="$PWD/state/dot_relay.url"
if ! command -v cloudflared >/dev/null 2>&1 || ! command -v setsid >/dev/null 2>&1; then
  printf '%s\n' 'HOLD: cloudflared or setsid is not installed' > "$receipt"
  exit 0
fi
cat > ops/nox_dot_receipt_relay.py <<'PY'
import fcntl, http.server, json, os, re, secrets, shutil, signal, subprocess, tempfile, threading, time
from datetime import datetime, timezone
from pathlib import Path
root = Path('/workspace/nox')
state = root / 'state'
out = state / 'dot_relay.url'
end = time.monotonic() + 1800
lock = (state / 'dot_relay.lock').open('a')
try:
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
except BlockingIOError:
    raise SystemExit(0)

def save(s):
    tmp = out.with_suffix('.tmp')
    tmp.write_text(s + '\n', encoding='utf-8')
    tmp.replace(out)

def utc(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')

def snapshot():
    now = time.time()
    latest = []
    for p in (root / 'control_reports').glob('slot*.txt'):
        if not re.fullmatch(r'slot\d{1,3}\.txt', p.name) or p.is_symlink():
            continue
        try:
            t = p.stat().st_mtime
            with p.open('rb') as f:
                head = f.readline(256).decode('ascii','replace')
            m = re.search(r'\brc=(-?\d{1,3})\b', head)
            if m:
                latest.append((t, p.stem, int(m.group(1))))
        except OSError:
            pass
    latest.sort(reverse=True)
    try:
        age = max(0, int(now - (state / 'poller.hb').stat().st_mtime))
    except OSError:
        age = None
    return json.dumps({'schema':'nox.dot-receipt.v1','as_of':utc(now),
                       'poller_age_s':age,
                       'slots':[{'slot':slot,'at':utc(t),'exit_code':rc} for t,slot,rc in latest[:6]]},
                      separators=(',',':')).encode('ascii')

secret_path = '/' + secrets.token_urlsafe(27)
cached = snapshot()
def refresh():
    global cached
    while time.monotonic() < end:
        time.sleep(30)
        cached = snapshot()

class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass
    def do_GET(self):
        if time.monotonic() >= end or not secrets.compare_digest(self.path.encode(),secret_path.encode()):
            self.send_error(404)
            return
        data = cached
        self.send_response(200)
        self.send_header('Content-Type','application/json; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)

server = http.server.ThreadingHTTPServer(('127.0.0.1',0),H)
threading.Thread(target=server.serve_forever,daemon=True).start()
threading.Thread(target=refresh,daemon=True).start()
save('WAIT: opening tunnel')
with tempfile.TemporaryDirectory(prefix='nox-dot-') as tmp:
    logpath = Path(tmp) / 'tunnel.log'
    with logpath.open('wb') as log:
        proc = subprocess.Popen([shutil.which('cloudflared'),'tunnel','--url',
                                 'http://127.0.0.1:'+str(server.server_port),'--no-autoupdate'],
                                stdout=log,stderr=log,stdin=subprocess.DEVNULL,
                                env={'PATH':os.environ.get('PATH','/usr/bin:/bin'),'HOME':tmp})
        def finish(*_):
            raise SystemExit(0)
        signal.signal(signal.SIGTERM,finish)
        try:
            found = False
            while proc.poll() is None and time.monotonic() < end:
                if not found:
                    data = logpath.read_bytes()[:65536]
                    m = re.search(rb'https://[a-z0-9-]+\.trycloudflare\.com\b',data)
                    if m:
                        save(m.group().decode('ascii') + secret_path)
                        found = True
                time.sleep(2)
            save('STOP: test expired' if time.monotonic() >= end else 'HOLD: tunnel did not remain online')
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=4)
            except subprocess.TimeoutExpired:
                proc.kill()
            server.server_close()
PY
python3 -m py_compile ops/nox_dot_receipt_relay.py
nohup setsid python3 -I /workspace/nox/ops/nox_dot_receipt_relay.py </dev/null >/workspace/nox/state/dot_relay_local.log 2>&1 &
printf '%s\n' 'Started bounded read-only relay; URL in state/dot_relay.url, not in GitHub or slot output.'
