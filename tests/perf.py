#!/usr/bin/env python3
"""Профиль производительности РЕЗОНАНСА (Chromium + CDP). Печатает метрики, пишет JSON (--out) для таблицы «до/после».
  python3 tests/perf.py [--out tests/perf-last.json] [--budget]     --budget → exit 1, если превышены бюджеты (см. BUDGET)
Сценарии: (1) поток длинного ответа 1114 кадров ×8 (стресс); (2) история 300 сообщений: открытие, прокрутка вверх (автодогрузка), переключение; (3) построение карточки (cardify) на 1000+ блоков.
Метрики: longtask (≥50 мс: число/сумма/макс), кадры rAF (p50/p95/max, доля >33 мс), CDP: ScriptDuration/LayoutDuration/RecalcStyleDuration, число DOM-узлов."""
import argparse, json, os, statistics, sys, time
from playwright.sync_api import sync_playwright
ap = argparse.ArgumentParser(); ap.add_argument('--out'); ap.add_argument('--budget', action='store_true'); ap.add_argument('--label', default='run'); a = ap.parse_args()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); URL = 'file://' + os.path.join(ROOT, 'preview', 'rezonans_redesign.html')
PROBE = """(() => { window.__p = { lt: [], fr: [], t0: performance.now() };
  try { new PerformanceObserver((l) => { for (const e of l.getEntries()) window.__p.lt.push(e.duration); }).observe({ entryTypes: ['longtask'] }); } catch (e) {}
  let last = performance.now(); const tick = (t) => { window.__p.fr.push(t - last); last = t; window.__p.raf = requestAnimationFrame(tick); }; window.__p.raf = requestAnimationFrame(tick); })();"""
def summ(p):
    fr = sorted(p['fr'][2:]) or [0]; lt = p['lt']
    return {'longtasks': len(lt), 'longtask_total_ms': round(sum(lt)), 'longtask_max_ms': round(max(lt)) if lt else 0, 'frames': len(fr), 'frame_p50_ms': round(statistics.median(fr), 1),
            'frame_p95_ms': round(fr[int(len(fr) * .95) - 1], 1) if len(fr) > 1 else 0, 'frame_max_ms': round(fr[-1]), 'janky_pct': round(100 * sum(1 for x in fr if x > 50) / len(fr), 1)}   # janky = кадр >50 мс (пол headless-рендера ≈33 мс)
def cdp(pg, c):
    m = {x['name']: x['value'] for x in c.send('Performance.getMetrics')['metrics']}; return {k: m.get(k, 0) for k in ['ScriptDuration', 'LayoutDuration', 'RecalcStyleDuration', 'TaskDuration', 'Nodes']}
def diff(b, e): return {k: (round((e[k] - b[k]) * 1000) if k != 'Nodes' else int(e[k])) for k in e}   # мс
out = {}
with sync_playwright() as p:
    br = p.chromium.launch(); 
    def page(init=None):
        ctx = br.new_context(viewport={'width': 1440, 'height': 900}, color_scheme='dark'); ctx.add_init_script("localStorage.setItem('nox.scheme','dark')");
        if init: ctx.add_init_script(init)
        pg = ctx.new_page(); c = ctx.new_cdp_session(pg); c.send('Performance.enable'); return pg, c
    # (1) поток 1114 кадров
    pg, c = page(); pg.goto(URL); pg.wait_for_selector('nox-chat .feed'); time.sleep(.8); pg.select_option('#pvSc', 'long'); pg.click('#pvSp'); pg.click('#pvSp')   # ×8
    pg.evaluate(PROBE); b = cdp(pg, c); t0 = time.time(); pg.fill('nox-chat #inp', 'тест'); pg.keyboard.press('Enter'); pg.wait_for_function("document.querySelectorAll('nox-chat .msg.assistant').length>0"); pg.wait_for_function("!document.querySelector('nox-chat').busy", timeout=240000)
    wall = time.time() - t0; time.sleep(.5); e = cdp(pg, c); s = summ(pg.evaluate('window.__p')); sr = pg.evaluate("(() => { const m = document.querySelector('nox-chat .msg.assistant:last-child'); return { blocks: m.querySelectorAll('.cb').length, nodes: m.querySelectorAll('*').length }; })()")
    out['stream_1114'] = {**s, 'wall_s': round(wall, 1), 'cdp_ms': diff(b, e), **sr}; pg.context.close()
    # (2) история 300 сообщений
    seed = "(() => { try { const cid='hist-seed-300'; localStorage.setItem('nox.wow.cur', cid); localStorage.setItem('nox.chat.threads', JSON.stringify([{id:cid,title:'История',project:'',ts:Date.now()}])); const m=[]; for(let i=0;i<300;i++){ m.push({role:i%2?'assistant':'user', content: i%2 ? '## Ответ '+(i+1)+'\\n\\nТекст ответа номер '+(i+1)+'. Список:\\n\\n- раз\\n- два\\n\\n| a | b |\\n|---|---|\\n| 1 | 2 |\\n\\n```py\\nprint('+i+')\\n```' : 'Вопрос номер '+(i+1), ts: Date.now()-1e6+i*1000}); } localStorage.setItem('nox.chat.msgs.'+cid, JSON.stringify(m)); } catch(e){} })();"
    pg, c = page(seed); b = cdp(pg, c); pg.add_init_script(PROBE) if False else None; t0 = time.time(); pg.goto(URL); pg.wait_for_selector('nox-chat #feed .msg', timeout=60000); open_ms = round((time.time() - t0) * 1000); time.sleep(1.5); e = cdp(pg, c)
    n0 = pg.locator('nox-chat #feed .msg').count(); out['history_300_open'] = {'open_ms': open_ms, 'msgs_in_dom': n0, 'cdp_ms': diff(b, e)}
    pg.evaluate(PROBE); b = cdp(pg, c)
    for _ in range(14): pg.mouse.move(700, 400); pg.mouse.wheel(0, -900); time.sleep(.06)
    pg.eval_on_selector('nox-chat #feed', 'e=>{e.scrollTop=0}'); time.sleep(1.2)
    for _ in range(14): pg.mouse.wheel(0, -900); time.sleep(.06)
    time.sleep(1.0); e = cdp(pg, c); out['history_300_scroll'] = {**summ(pg.evaluate('window.__p')), 'msgs_in_dom': pg.locator('nox-chat #feed .msg').count(), 'cdp_ms': diff(b, e)}; pg.context.close()
    # (3) сборка карточки на огромном ответе: инкрементальный StreamRenderer vs наивная полная пересборка (как в раунде 1)
    import http.server, socketserver, threading
    class Q(http.server.SimpleHTTPRequestHandler):
        def __init__(s, *x, **k): super().__init__(*x, directory=ROOT, **k)
        def log_message(s, *x): pass
        def end_headers(s):
            if s.path.split('?')[0].endswith(('.js', '.mjs')): s.send_header('Content-Type', 'text/javascript; charset=utf-8')
            super().end_headers()
    socketserver.TCPServer.allow_reuse_address = True; srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), Q); threading.Thread(target=srv.serve_forever, daemon=True).start()
    pg = br.new_page(); pg.goto(f'http://127.0.0.1:{srv.server_address[1]}/tests/harness.html'); pg.wait_for_function('window.__done === true', timeout=120000)
    out['cardify_1000_blocks'] = pg.evaluate(open(os.path.join(ROOT, 'tests', 'perf-cardify.js'), encoding='utf-8').read())
    srv.shutdown(); pg.close(); br.close()
print(json.dumps(out, ensure_ascii=False, indent=1))
if a.out: json.dump({'label': a.label, **out}, open(a.out, 'w'), ensure_ascii=False, indent=1)
BUDGET = {'stream_1114': {'longtask_max_ms': 250, 'janky_pct': 40}, 'history_300_open': {'open_ms': 2500}, 'history_300_scroll': {'longtask_max_ms': 300}, 'cardify_1000_blocks': {'incremental_worst_frame_ms': 120, 'final_cardify_ms': 1500}}
if a.budget:
    bad = [f'{k}.{m}={out[k][m]}>{v}' for k, d in BUDGET.items() for m, v in d.items() if out[k][m] > v]
    print('БЮДЖЕТ:', 'превышен: ' + '; '.join(bad) if bad else 'ок'); sys.exit(1 if bad else 0)
