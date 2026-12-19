#!/usr/bin/env python3
"""Проверка ссылок: index.html (href/src), статические/динамические import в src/**/*.js, @import/url() в CSS, пути ./... и /src/... в строках.
Запуск из корня репо: python3 -I tools/refs_check.py ; rc=1 при отсутствующих файлах. Вывод: список (источник -> цель)."""
import re, os, sys
miss = []; n = 0
def chk(src, base, ref):
    global n
    ref = ref.split('#')[0].split('?')[0]
    if not ref or re.match(r'^(https?:|data:|blob:|mailto:|tel:|javascript:|//)', ref) or '${' in ref or ref.startswith('{') or ref.endswith(('-', '/')): return
    p = os.path.normpath(os.path.join(base if not ref.startswith('/') else '.', ref.lstrip('/') if ref.startswith('/') else ref))
    n += 1
    if not os.path.exists(p): miss.append((src, ref))
for root, _, fs in os.walk('.'):
    if any(x in root for x in ('.git', 'node_modules', 'vendor', 'logs', 'deploy')): continue
    for f in fs:
        path = os.path.join(root, f)
        if not f.endswith(('.js', '.mjs', '.css', '.html', '.webmanifest')): continue
        t = open(path, encoding='utf-8', errors='replace').read()
        base = root
        if f.endswith(('.js', '.mjs')):
            for m in re.finditer(r'''(?:import\s[^'"()]*?from\s*|import\s*\(\s*|import\s+|export\s[^'"]*?from\s*)['"](\.{1,2}/[^'"]+)['"]''', t): chk(path, base, m.group(1))
            for m in re.finditer(r'''new URL\(\s*['"](\.{1,2}/[^'"]+)['"]\s*,\s*import\.meta\.url''', t): chk(path, base, m.group(1))
        elif f.endswith('.css'):
            for m in re.finditer(r'''@import\s+(?:url\()?['"]?([^'")\s;]+)''', t): chk(path, base, m.group(1))
            for m in re.finditer(r'''url\(\s*['"]?([^'")\s]+)''', t): chk(path, base, m.group(1))
        elif f == 'index.html' and root == '.':
            for m in re.finditer(r'''(?:href|src)=["']([^"']+)["']''', t): chk(path, base, m.group(1))
        elif f.endswith('.webmanifest'):
            for m in re.finditer(r'''"(?:src|start_url|url)"\s*:\s*"([^"]+)"''', t): chk(path, base, m.group(1))
# динамические: ai.js MODS -> src/ai-<m>.js|css ; routes page -> PAGES(router.js) ; section/hub-страницы
t = open('src/pages/ai.js', encoding='utf-8').read()
mm = re.search(r"const MODS = \[(.*?)\]", t)
for m in re.findall(r"'([\w-]+)'", mm.group(1) if mm else ''):
    for ext in ('js', 'css'):
        n += 1
        if not os.path.exists('src/ai-%s.%s' % (m, ext)): miss.append(('src/pages/ai.js MODS', 'src/ai-%s.%s' % (m, ext)))
rt = open('src/router.js', encoding='utf-8').read(); pages = set(re.findall(r"(\w+)\s*:\s*\(\)\s*=>\s*import\('\./pages/([\w-]+)\.js'\)", rt))
pageids = {a for a, _ in pages}
for pid in re.findall(r"page:\s*'([\w-]+)'", open('src/routes.js', encoding='utf-8').read()):
    n += 1
    if pid not in pageids and pid not in ('section', 'hub') and not os.path.exists('src/pages/%s.js' % pid): miss.append(('src/routes.js page', pid))
print('проверено ссылок:', n, '; отсутствуют:', len(miss))
for s, r in miss: print(' ', s, '->', r)
sys.exit(1 if miss else 0)
