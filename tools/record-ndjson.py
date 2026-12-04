#!/usr/bin/env python3
"""Записать РЕАЛЬНЫЙ NDJSON-поток мозга в tests/fixtures (вместо синтетики). Только чтение: один POST /api/turn.
  python3 tools/record-ndjson.py --base http://127.0.0.1:8081 --prompt "..." --out tests/fixtures/real_x.ndjson
Токен (если нужен) берётся из окружения NOX_TOKEN, в файл не пишется. Формат строки: {"t":..., ...} как в остальных фикстурах."""
import argparse, json, os, sys, urllib.request
ap = argparse.ArgumentParser(); ap.add_argument('--base', default='http://127.0.0.1:8081'); ap.add_argument('--path', default='/api/turn'); ap.add_argument('--prompt', required=True); ap.add_argument('--out', required=True); a = ap.parse_args()
h = {'Content-Type': 'application/json'}
if os.environ.get('NOX_TOKEN'): h['Authorization'] = 'Bearer ' + os.environ['NOX_TOKEN']
req = urllib.request.Request(a.base + a.path, json.dumps({'conversation_id': 'rec-' + os.urandom(4).hex(), 'message': a.prompt, 'mode': 'auto', 'length': 'auto', 'source': 'full'}).encode(), h)
n = 0
with urllib.request.urlopen(req, timeout=300) as r, open(a.out, 'w') as f:
    for line in r:
        line = line.decode().strip()
        if not line: continue
        try: o = json.loads(line)
        except Exception: continue
        if 'type' in o and 't' not in o: o['t'] = o.pop('type')
        f.write(json.dumps(o, ensure_ascii=False) + '\n'); n += 1
print(f'записано {n} кадров → {a.out}', file=sys.stderr)
