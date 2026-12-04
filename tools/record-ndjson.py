#!/usr/bin/env python3
"""Записать РЕАЛЬНЫЙ NDJSON-поток мозга (один POST /api/turn, только чтение) → tests/fixtures/recorded/<имя>.ndjson (+ .meta.json) и прогнать контракт-линтер.
Эти записи подхватывают replay-server.py (раньше синтетики) и tests/run.py (линт) — так следующий смоук против :8081 сразу пополняет тестовый набор.

  python3 tools/record-ndjson.py --name diagram --prompt "Покажи состав атмосферы Земли в процентах"
  python3 tools/record-ndjson.py --name photo   --prompt "Как выглядит аргонавт? Покажи фото"
  python3 tools/record-ndjson.py --name long    --prompt "Какую базу данных выбрать для сервиса отчётов? Сравни и покажи пример"
  python3 tools/record-ndjson.py --name stop    --prompt "Напиши подробный план миграции на 2000 слов" --stop-after 2.5     # запишет и честный STOP
  python3 tools/record-ndjson.py --name error   --prompt "..." --keep-failed                                                # запишет и неудачный ход (ошибка мозга)

  --base      по умолчанию http://127.0.0.1:8081 (staging). НЕ-loopback адрес отвергается, пока нет --allow-remote.
  токен (если нужен) — из окружения NOX_TOKEN (или --token-env ИМЯ); в файлы НЕ пишется. Бэкенд и :8080 этот скрипт не меняет: только POST /api/turn и (для --stop-after) POST /api/turn/stop.
  в .meta.json: prompt, дата, base (без токена), число кадров, sha256, ms[] — задержки кадров (replay-server может воспроизвести реальный темп: --real-pace)."""
import argparse, hashlib, json, os, sys, threading, time, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ndjson_lint import lint
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); REC = os.path.join(ROOT, 'tests', 'fixtures', 'recorded')
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('--base', default='http://127.0.0.1:8081'); ap.add_argument('--path', default='/api/turn'); ap.add_argument('--prompt', required=True)
ap.add_argument('--name'); ap.add_argument('--out', help='явный путь вместо recorded/<name>.ndjson'); ap.add_argument('--mode', default='auto'); ap.add_argument('--length', default='auto'); ap.add_argument('--source', default='full')
ap.add_argument('--timeout', type=int, default=300); ap.add_argument('--stop-after', type=float, help='через N сек. послать /api/turn/stop (запись сценария STOP)')
ap.add_argument('--keep-failed', action='store_true', help='сохранять и потоки с error/без done'); ap.add_argument('--token-env', default='NOX_TOKEN'); ap.add_argument('--allow-remote', action='store_true')
a = ap.parse_args()
host = urllib.parse.urlparse(a.base).hostname or ''
if host not in ('127.0.0.1', 'localhost', '::1') and not a.allow_remote: sys.exit(f'отказ: base={a.base} не loopback (канон: только staging :8081 на этой машине). --allow-remote — осознанно.')
if not (a.name or a.out): sys.exit('нужно --name или --out')
out = a.out or os.path.join(REC, a.name + '.ndjson'); os.makedirs(os.path.dirname(out), exist_ok=True)
h = {'Content-Type': 'application/json'}; tok = os.environ.get(a.token_env)
if tok: h['Authorization'] = 'Bearer ' + tok
cid = 'rec-' + os.urandom(4).hex(); rid = {'v': None}
body = {'conversation_id': cid, 'message': a.prompt, 'mode': a.mode, 'length': a.length, 'source': a.source}
frames, ms = [], []; t0 = time.time()
def stopper():
    time.sleep(a.stop_after)
    try: urllib.request.urlopen(urllib.request.Request(a.base + '/api/turn/stop', json.dumps({'conversation_id': cid, 'rid': rid['v'], 'turn_id': rid['v']}).encode(), h), timeout=10).read(); print(f'[stop] послан через {a.stop_after}s', file=sys.stderr)
    except Exception as e: print('[stop] не удалось:', e, file=sys.stderr)
if a.stop_after: threading.Thread(target=stopper, daemon=True).start()
try:
    with urllib.request.urlopen(urllib.request.Request(a.base + a.path, json.dumps(body).encode(), h), timeout=a.timeout) as r:
        if 'ndjson' not in (r.headers.get('Content-Type') or ''): print('[warn] Content-Type не ndjson:', r.headers.get('Content-Type'), file=sys.stderr)
        for line in r:
            line = line.decode('utf-8', 'replace').strip()
            if not line: continue
            try: o = json.loads(line)
            except Exception: print('[warn] не-JSON строка пропущена:', line[:80], file=sys.stderr); continue
            if 'type' in o and 't' not in o: o['t'] = o.pop('type')    # на случай иной схемы имён — приводим к контракту клиента
            if o.get('t') == 'meta': rid['v'] = o.get('rid') or o.get('turn_id')
            frames.append(o); ms.append(round((time.time() - t0) * 1000))
except urllib.error.HTTPError as e: sys.exit(f'HTTP {e.code} от {a.base}{a.path}: {e.read()[:200]!r} (токен? бэкенд поднят?)')
except Exception as e: sys.exit(f'нет связи с {a.base}: {e}')
E, W, st = lint(frames)
print(f'кадров {len(frames)}, символов {st["chars"]}, виды: {",".join(st["kinds"]) or "-"}; за {ms[-1] / 1000:.1f}s' if frames else 'пустой поток', file=sys.stderr)
for x in E: print('  ERROR', x, file=sys.stderr)
for x in W: print('  warn ', x, file=sys.stderr)
failed = bool(E) or 'error' in st['kinds'] or not any(f.get('t') == 'done' for f in frames)
if failed and not a.keep_failed: sys.exit('поток с ошибкой/без done не сохранён (нужно именно такой сценарий — добавьте --keep-failed)')
with open(out, 'w', encoding='utf-8') as f:
    for fr in frames: f.write(json.dumps(fr, ensure_ascii=False) + '\n')
meta = {'synthetic': False, 'prompt': a.prompt, 'recorded': time.strftime('%Y-%m-%dT%H:%M:%S'), 'base': f'{a.base}', 'path': a.path, 'frames': len(frames), 'chars': st['chars'], 'kinds': st['kinds'], 'sha256': hashlib.sha256(open(out, 'rb').read()).hexdigest(), 'ms': ms, 'lint': {'errors': E, 'warnings': W}}
json.dump(meta, open(out[:-len('.ndjson')] + '.meta.json', 'w'), ensure_ascii=False, indent=1)
print(f'записано → {out}')
