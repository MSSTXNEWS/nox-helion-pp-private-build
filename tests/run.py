#!/usr/bin/env python3
"""Запуск автотестов РЕЗОНАНСА в реальном Chromium (Playwright). Без npm-зависимостей.
  python3 tests/run.py            → поднимает локальный сервер на свободном порту, гоняет tests/harness.html, печатает PASS/FAIL, exit 0/1
  python3 tests/run.py --shots    → ещё и скриншот результата
Требуется: pip install playwright && playwright install chromium (на сервере уже есть)."""
import http.server, socketserver, threading, os, sys, json, glob, argparse
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tools'))
from ndjson_lint import lint_file
_ap = argparse.ArgumentParser(); _ap.add_argument('--browser', default='chromium', choices=['chromium', 'firefox', 'webkit']); _ap.add_argument('--shots', action='store_true'); _a = _ap.parse_args()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
class Q(http.server.SimpleHTTPRequestHandler):
    def __init__(s, *a, **k): super().__init__(*a, directory=ROOT, **k)
    def log_message(s, *a): pass
    def end_headers(s):
        if s.path.endswith('.js') or s.path.endswith('.mjs'): s.send_header('Content-Type', 'text/javascript; charset=utf-8')
        super().end_headers()
socketserver.TCPServer.allow_reuse_address = True
srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), Q); port = srv.server_address[1]; threading.Thread(target=srv.serve_forever, daemon=True).start()
bad = 0
with sync_playwright() as p:
    b = getattr(p, _a.browser).launch(); pg = b.new_page(viewport={'width': 1280, 'height': 800}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: errs.append('console.error: ' + m.text) if m.type == 'error' else None)
    pg.goto(f'http://127.0.0.1:{port}/tests/harness.html'); pg.wait_for_function('window.__done === true', timeout=120000)
    res = pg.evaluate('window.__results')
    for r in res:
        print(('PASS ' if r['ok'] else 'FAIL ') + r['name'] + f"  ({r['ms']} мс)"); 
        if not r['ok']: print('     ' + r['err']); bad += 1
    if _a.shots: pg.screenshot(path=os.path.join(ROOT, 'tests', 'last-run.png'))
    errs = [e for e in errs if 'favicon' not in e and 'Failed to load resource' not in e]
    if errs: print('JS-ошибки страницы:'); [print('  ', e) for e in errs[:10]]; bad += 1
    b.close()
fx = sorted(glob.glob(os.path.join(ROOT, 'tests', 'fixtures', '*.ndjson')) + glob.glob(os.path.join(ROOT, 'tests', 'fixtures', 'recorded', '*.ndjson')))
for f in fx:
    e, w, st = lint_file(f); print(('FAIL ' if e else 'PASS ') + 'контракт NDJSON: ' + os.path.relpath(f, ROOT) + f"  ({st['frames']} кадров)")
    for x in e: print('     ' + x)
    bad += bool(e); res.append({'ok': not e})
srv.shutdown(); print(f"\n{len(res) - sum(1 for r in res if not r['ok'])}/{len(res)} тестов прошло" + (', ЕСТЬ ПАДЕНИЯ' if bad else '')); sys.exit(1 if bad else 0)
