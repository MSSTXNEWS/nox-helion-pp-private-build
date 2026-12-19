#!/usr/bin/env python3
"""Пересчёт __WB_MANIFEST в sw.js: revision = sha256(файл)[:12]; пропавшие файлы убираются; новые src/*, icons/*, offline.* добавляются.
Запуск из корня репо: python3 tools/regen_sw_precache.py (-I рекомендуется)."""
import re, json, hashlib, os, sys
s = open('sw.js', encoding='utf-8').read()
m = re.search(r'self\.__WB_MANIFEST=(\[.*?\]);', s, re.S)
items = json.loads(m.group(1))
urls = [i['url'] for i in items]
def walk(d):
    for r, _, fs in os.walk(d):
        for f in fs:
            yield os.path.join(r, f).replace(os.sep, '/')
LAZY = ('.wasm', '.onnx', '.lazy.js')  # тяжёлое: не в precache, грузится лениво (runtime-cache nox-static, stale-while-revalidate)
for d in ('src', 'icons', 'vendor/vad-web'):
    for u in walk(d):
        if u not in urls and not u.endswith(('.patch', '.md', '.map') + LAZY) and not u.endswith('SHA256SUMS.txt'): urls.append(u)
for u in ('offline.html', 'offline.js', 'manifest.webmanifest', 'index.html'):
    if u not in urls and os.path.exists(u): urls.append(u)
out = []
for u in urls:
    if u == 'config.runtime.js' or u.endswith(LAZY) or not os.path.isfile(u): continue
    out.append({'url': u, 'revision': hashlib.sha256(open(u, 'rb').read()).hexdigest()[:12]})
body = json.dumps(out, ensure_ascii=False, separators=(',', ':'))
ver = hashlib.sha256(body.encode()).hexdigest()[:10]
s = s.replace(m.group(0), 'self.__WB_MANIFEST=' + body + ';', count=1)
s = re.sub(r'self\.__NOX_SW_VERSION="[0-9a-f]+"', f'self.__NOX_SW_VERSION="{ver}"', s, count=1)
s = re.sub(r'Версия [0-9a-f]+; файлов в предкэше: \d+', f'Версия {ver}; файлов в предкэше: {len(out)}', s, count=1)
open('sw.js', 'w', encoding='utf-8').write(s)
print('entries', len(out), 'version', ver)
