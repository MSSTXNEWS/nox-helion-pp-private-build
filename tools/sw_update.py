#!/usr/bin/env python3
"""Обновляет ревизии изменённых файлов в precache sw.js и добавляет новые (после правок без сборщика)."""
import re, json, hashlib, subprocess, os
os.chdir(os.path.join(os.path.dirname(__file__), '..'))
run = lambda *a: subprocess.run(a, capture_output=True, text=True, check=True).stdout.splitlines()
changed = run('git', 'diff', '--name-only', 'HEAD') + run('git', 'ls-files', '--others', '--exclude-standard')
s = open('sw.js', encoding='utf-8').read()
m = re.search(r'self\.__WB_MANIFEST=(\[.*?\]);', s)
L = json.loads(m[1]); U = {x['url']: x for x in L}
h = lambda f: hashlib.md5(open(f, 'rb').read()).hexdigest()[:12]
gone = [x['url'] for x in L if not os.path.isfile(x['url'])]   # удалённый файл в прекеше валит установку SW
L = [x for x in L if x['url'] not in gone]; U = {x['url']: x for x in L}
if gone: print('removed from precache:', len(gone))
n = 0
for f in changed:
    if f == 'sw.js' or f.startswith('tools/') or f == 'cards-demo.html' or not os.path.isfile(f): continue
    if f in U: U[f]['revision'] = h(f)
    else: L.append({'url': f, 'revision': h(f)})
    n += 1
s = s[:m.start(1)] + json.dumps(L, ensure_ascii=False, separators=(',', ':')) + s[m.end(1):]
ver = hashlib.md5(json.dumps(L).encode()).hexdigest()[:11]
s = re.sub(r'__NOX_SW_VERSION="\w+"', f'__NOX_SW_VERSION="{ver}"', s)
open('sw.js', 'w', encoding='utf-8').write(s)
print(n, 'files in precache updated, version', ver)
