#!/usr/bin/env python3
"""G-SHELL: ворота оболочки. Верх 22, низ 10+◐+10, телефон 6+◐, все адреса есть в routes.js."""
import json, re, sys, pathlib
R = pathlib.Path(__file__).resolve().parents[2]
reg = json.loads((R / 'data/shell.registry.json').read_text(encoding='utf-8'))
routes = set(re.findall(r"id: '([a-z0-9-]+)'", (R / 'src/routes.js').read_text(encoding='utf-8')))
top = [l for c in reg['top'] for l in c['links']]; dock = [d[0] for d in reg['dock']]
bad = []
if len(top) != 22: bad.append(f'верх {len(top)} != 22')
if len(dock) != 21 or dock[10] != 'chat': bad.append('низ не 10+◐+10')
if len(reg['mobile']['tiles']) != 6: bad.append('телефон не 6+◐')
for h in [l['h'] for l in top if l['h'].startswith('#/')] + ['#/' + d for d in dock + reg['mobile']['tiles']]:
    if h.split('/')[1] not in routes: bad.append('нет адреса ' + h)
for f in set(dock):
    if not (R / f'vendor/pics/{f}.webp').exists(): bad.append('нет картинки ' + f)
print('G-SHELL:', 'PASS' if not bad else 'FAIL ' + '; '.join(bad)); sys.exit(bool(bad))
