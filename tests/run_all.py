#!/usr/bin/env python3
"""Полный прогон РЕЗОНАНСА: матрица браузер × набор (unit/cardify · e2e · a11y) + бюджет производительности (Chromium).
  python3 tests/run_all.py                              → chromium
  python3 tests/run_all.py --browsers chromium,firefox,webkit   (нужны `playwright install firefox webkit`; нет браузера → «n/a», это НЕ PASS)
  python3 tests/run_all.py --no-perf --no-e2e
Код выхода 0 = все ДОСТУПНЫЕ браузеры прошли все наборы."""
import argparse, os, re, subprocess, sys
from playwright.sync_api import sync_playwright
ap = argparse.ArgumentParser(); ap.add_argument('--browsers', default='chromium'); ap.add_argument('--no-perf', action='store_true'); ap.add_argument('--no-e2e', action='store_true'); a = ap.parse_args()
T = os.path.dirname(os.path.abspath(__file__)); rows = []; bad = 0
def avail(b):
    try:
        with sync_playwright() as p: getattr(p, b).launch().close(); return True, ''
    except Exception as e: return False, str(e).split('\n')[0][:90]
def run(cmd):
    r = subprocess.run([sys.executable] + cmd, capture_output=True, text=True, cwd=os.path.dirname(T)); out = r.stdout + r.stderr
    m = re.findall(r'(\d+)/(\d+) [^\n]*', out); return r.returncode == 0, (f'{m[-1][0]}/{m[-1][1]}' if m else ('ok' if r.returncode == 0 else 'ошибка'))
for b in a.browsers.split(','):
    ok, why = avail(b)
    if not ok: rows.append((b, 'n/a', 'n/a', 'n/a', 'браузер не установлен/недоступен: ' + why)); continue
    r1 = run([os.path.join(T, 'run.py'), '--browser', b]); r2 = (True, 'пропущен') if a.no_e2e else run([os.path.join(T, 'e2e.py'), '--browser', b]); r3 = run([os.path.join(T, 'a11y.py'), '--browser', b])
    bad += sum(not x[0] for x in (r1, r2, r3)); rows.append((b, ('PASS ' if r1[0] else 'FAIL ') + r1[1], ('PASS ' if r2[0] else 'FAIL ') + r2[1], ('PASS ' if r3[0] else 'FAIL ') + r3[1], ''))
print('\n| браузер | unit+контракт | e2e | a11y | примечание |\n|---|---|---|---|---|')
for r in rows: print('| ' + ' | '.join(r) + ' |')
if not a.no_perf:
    ok, s = run([os.path.join(T, 'perf.py'), '--budget']); print('\nперформанс-бюджет (Chromium):', 'PASS' if ok else 'FAIL'); bad += not ok
sys.exit(1 if bad else 0)
