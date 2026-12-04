#!/usr/bin/env python3
"""Локальный сервер для проверки РЕЗОНАНСА. Только 127.0.0.1, ничего не пишет на диск.
  A) «мозг-имитатор» (по умолчанию): статика репо + POST /api/turn отдаёт NDJSON-фикстуры реальной формы (tests/fixtures/*.ndjson и tests/fixtures/recorded/*.ndjson) с темпом,
     уважает POST /api/turn/stop (поток обрывается кадром done/cancelled — как _finish_json в serve_web_8080.sh). На нём ТЕ ЖЕ e2e, что на настоящем мозге:
        python3 tools/replay-server.py --port 8099 &
        python3 tests/e2e.py --url 'http://127.0.0.1:8099/index.html#/chat' --real --shots tests/shots-real        # репетиция --real без сервера NOX
  B) --proxy http://127.0.0.1:8081 : /api/* и /v7/* проксируются на РЕАЛЬНЫЙ мозг staging, статика — из этой ветки (web-live и :8080 не затрагиваются).
  --fixture ID   всегда отдавать один сценарий (pie|photo|long|council|chart|cut|error|stopped|flow|<имя из recorded/>)
  --pace-ms N    пауза между delta (по умолчанию 12) · --real-pace  — повторить реальные задержки из recorded/*.meta.json (ms[])
Выбор сценария по тексту запроса — как в превью (ключевые слова); запись из recorded/ с тем же prompt имеет приоритет."""
import argparse, glob, http.server, json, os, re, threading, time, urllib.request, socketserver
ap = argparse.ArgumentParser(); ap.add_argument('--port', type=int, default=8099); ap.add_argument('--proxy'); ap.add_argument('--fixture'); ap.add_argument('--pace-ms', type=float, default=12); ap.add_argument('--real-pace', action='store_true'); a = ap.parse_args()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FX = os.path.join(ROOT, 'tests', 'fixtures')
KW = [('pie', r'атмосфер|состав|процент|диаграмм'), ('photo', r'фото|как выглядит|аргонавт|осьмин'), ('flow', r'схем[уой].*(процесс|архитектур|миграц)|нарисуй схему'), ('long', r'баз[уы]|сравн|отчёт|sql|подробн'),
      ('council', r'rust|переписыв|совет|консилиум'), ('chart', r'график|возраст|аудитор'), ('cut', r'план|миграц|обрыв'), ('error', r'ошибк'), ('stopped', r'останов|стоп')]
FILES = {'pie': 'pie_diagram', 'photo': 'photo_wikipedia', 'long': 'long_stream', 'council': 'cascade_council', 'chart': 'lt18_chart', 'cut': 'unclosed_fence', 'error': 'error_midstream', 'stopped': 'stopped_midstream', 'flow': 'diagram_flowchart'}
def load(path):
    out = []
    for l in open(path, encoding='utf-8'):
        l = l.strip()
        if l: out.append(json.loads(l))
    return out
def meta_of(path):
    try: return json.load(open(path[:-len('.ndjson')] + '.meta.json', encoding='utf-8'))
    except Exception: return {}
REC = {}
for p in sorted(glob.glob(os.path.join(FX, 'recorded', '*.ndjson'))): m = meta_of(p); REC[os.path.basename(p)[:-7]] = {'frames': load(p), 'prompt': m.get('prompt', ''), 'ms': m.get('ms')}
def pick(msg):
    msg = msg or ''
    if a.fixture:
        if a.fixture in REC: return a.fixture, REC[a.fixture]['frames'], REC[a.fixture]['ms']
        return a.fixture, load(os.path.join(FX, FILES.get(a.fixture, a.fixture) + '.ndjson')), None
    for k, r in REC.items():
        if r['prompt'] and r['prompt'].strip() == msg.strip(): return 'recorded/' + k, r['frames'], r['ms']
    for k, rx in KW:
        if re.search(rx, msg, re.I) and os.path.exists(os.path.join(FX, FILES[k] + '.ndjson')): return k, load(os.path.join(FX, FILES[k] + '.ndjson')), None
    return 'long', load(os.path.join(FX, 'long_stream.ndjson')), None
STOP = {}; SL = threading.Lock()
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s, *x, **k): super().__init__(*x, directory=ROOT, **k)
    def log_message(s, *x): pass
    def end_headers(s):
        if s.path.split('?')[0].endswith(('.js', '.mjs')): s.send_header('Content-Type', 'text/javascript; charset=utf-8')
        super().end_headers()
    def _json(s, o, st=200): b = json.dumps(o, ensure_ascii=False).encode(); s.send_response(st); s.send_header('Content-Type', 'application/json'); s.send_header('Content-Length', str(len(b))); s.end_headers(); s.wfile.write(b)
    def _proxy(s, body=None):
        rq = urllib.request.Request(a.proxy + s.path, body, {k: v for k, v in s.headers.items() if k.lower() in ('content-type', 'authorization', 'cookie')}, method=s.command)
        try:
            with urllib.request.urlopen(rq, timeout=600) as r:
                s.send_response(r.status); s.send_header('Content-Type', r.headers.get('Content-Type', 'application/json')); s.end_headers()
                while True:
                    c = r.readline() if 'ndjson' in (r.headers.get('Content-Type') or '') else r.read(65536)
                    if not c: break
                    s.wfile.write(c); s.wfile.flush()
        except Exception as e: s.send_error(502, str(e)[:100])
    def do_GET(s):
        p = s.path.split('?')[0]
        if a.proxy and (p.startswith('/api/') or p.startswith('/v7/') or p == '/health'): return s._proxy()
        if p in ('/v7/health', '/health'): return s._json({'ok': True, 'brain': 'replay-server', 'note': 'имитатор: сервер NOX не подключён'})
        if p.startswith('/api/conv'): return s._json({'known': False, 'messages': []})
        if p.startswith('/v7/'): return s._json({'ok': True, 'status': 'HOLD', 'reason': 'replay-server: источник не подключён'})
        return super().do_GET()
    def do_POST(s):
        n = int(s.headers.get('Content-Length') or 0); body = s.rfile.read(n) if n else b''
        if a.proxy and (s.path.startswith('/api/') or s.path.startswith('/v7/')): return s._proxy(body)
        try: b = json.loads(body or b'{}')
        except Exception: b = {}
        if s.path.startswith('/api/turn/stop'):
            with SL: STOP[b.get('conversation_id') or b.get('cid') or ''] = True; STOP[b.get('rid') or b.get('turn_id') or ''] = True
            return s._json({'ok': True, 'stopped': [b.get('rid') or b.get('turn_id')], 'replay': True})
        if s.path.startswith('/api/turn'):
            cid = b.get('conversation_id') or b.get('cid') or ''; name, frames, ms = pick(b.get('message') or b.get('q'))
            with SL: STOP.pop(cid, None)
            s.send_response(200); s.send_header('Content-Type', 'application/x-ndjson'); s.end_headers(); t0 = time.time(); rid = ''
            try:
                time.sleep(.25)
                for i, f in enumerate(frames):
                    if f.get('t') == 'meta': f = dict(f, cid=cid or f.get('cid')); rid = f.get('rid') or ''
                    with SL: stopped = STOP.get(cid) or (rid and STOP.get(rid))
                    if stopped and f.get('t') != 'done': s.wfile.write((json.dumps({'t': 'done', 'status': 'cancelled', 'path': 'cancelled'}) + '\n').encode()); s.wfile.flush(); return
                    s.wfile.write((json.dumps(f, ensure_ascii=False) + '\n').encode()); s.wfile.flush()
                    if a.real_pace and ms: time.sleep(max(0, (ms[i + 1] - ms[i]) / 1000) if i + 1 < len(ms) else 0)
                    elif f.get('t') == 'delta': time.sleep(a.pace_ms / 1000)
            except (BrokenPipeError, ConnectionResetError): pass
            return
        if s.path.startswith('/api/'): return s._json({'status': 'HOLD', 'reason': 'replay-server: эндпоинта нет'}, 404)
        s.send_error(404)
class T(socketserver.ThreadingMixIn, http.server.HTTPServer): daemon_threads = True; allow_reuse_address = True
print(f'http://127.0.0.1:{a.port}/  режим={"proxy→" + a.proxy if a.proxy else "имитатор (фикстуры: " + str(len(glob.glob(os.path.join(FX, "*.ndjson")))) + " + recorded: " + str(len(REC)) + ")"}', flush=True)
T(('127.0.0.1', a.port), H).serve_forever()
