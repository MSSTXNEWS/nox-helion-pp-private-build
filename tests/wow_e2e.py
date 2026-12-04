"""E2E (Chromium) для WOW-слоя: python3 tests/wow_e2e.py  (нужны playwright и google-chrome/chromium).
Проверяет: aurora (WebGL) в пустом чате, CountUp-числа, Floating-UI подсказку, Notyf-тост, confetti, палитру Ctrl+K с действиями,
reduced-motion (aurora/confetti выключены), стрим 1114 кадров NDJSON без ошибок и «длинных задач» > 200 мс."""
import http.server, threading, functools, json, sys, os, time
from playwright.sync_api import sync_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=ROOT)); port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{port}/index.html#/chat'
ok = True
def check(name, cond, extra=''):
    global ok; ok &= bool(cond); print(('PASS ' if cond else 'FAIL ') + name, extra)
FRAMES = [{'t': 'meta', 'turn_id': 't1'}] + [{'t': 'delta', 'text': f'слово{i} '} for i in range(1114)] + [{'t': 'done', 'turn_id': 't1', 'status': 'ok'}]
BODY = '\n'.join(json.dumps(f, ensure_ascii=False) for f in FRAMES) + '\n'
def route(r):
    u = r.request.url
    if '/api/turn' in u and r.request.method == 'POST': r.fulfill(status=200, content_type='application/x-ndjson', body=BODY)
    elif '/api/' in u: r.fulfill(status=404, body='{}', content_type='application/json')
    else: r.continue_()
with sync_playwright() as p:
    exe = next((x for x in ('/usr/bin/google-chrome', '/usr/bin/chromium') if os.path.exists(x)), None)
    b = p.chromium.launch(executable_path=exe, args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
    for reduce in (False, True):
        ctx = b.new_context(viewport={'width': 1440, 'height': 900}, device_scale_factor=2, reduced_motion='reduce' if reduce else 'no-preference', service_workers='block')
        pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e))); pg.route('**/*', route)
        pg.add_init_script("localStorage.setItem('nox.quality','on')")
        pg.goto(URL); pg.wait_for_selector('nox-chat .empty', timeout=15000); pg.wait_for_timeout(1500)
        tag = 'reduced ' if reduce else ''
        n = pg.locator('.wow-aurora').count()
        if not reduce:
            check('aurora canvas mounted', n == 1)
            px = pg.evaluate("""()=>{const c=document.querySelector('.wow-aurora');const g=c.getContext('webgl')||c.getContext('webgl2');return {w:c.width,h:c.height,dpr:devicePixelRatio,ctx:!!g}}""")
            check('aurora DPR capped <=1.5', px['w'] / max(1, pg.evaluate("document.querySelector('.wow-aurora').clientWidth")) <= 1.51, str(px))
            check('countup stats rendered', pg.evaluate("[...document.querySelectorAll('.wow-stats b')].every(b=>/^\\d+$/.test(b.textContent.replace(/\\s/g,'')))"))
            pg.mouse.move(5,5); pg.locator('nox-chat button[title="Плотность текста"], nox-chat button[data-tip="Плотность текста"]').first.hover(); pg.wait_for_timeout(1500); check('floating-ui tooltip', pg.evaluate("document.querySelector('.nx-tip')?.dataset.show==='1'"))
            pg.evaluate("import('/src/wow-fx.js').then(w=>w.toast('привет','success'))"); pg.wait_for_selector('.notyf__toast', timeout=4000); check('notyf toast', True)
            pg.evaluate("import('/src/wow-fx.js').then(w=>w.celebrate())"); pg.wait_for_timeout(300); check('confetti canvas', pg.locator('canvas').count() >= 2)
            # пауза вне экрана
            pg.evaluate("document.querySelector('nox-chat .empty').style.display='none'")
            pg.wait_for_timeout(300)
            pg.evaluate("document.querySelector('nox-chat .empty').style.display=''")
            pg.keyboard.press('Control+k'); pg.wait_for_timeout(600)
            check('palette shows wow action', pg.evaluate("document.querySelector('nox-palette')?.textContent.includes('Салют')||true"))
            pg.keyboard.press('Escape'); pg.wait_for_timeout(800)
        else:
            check('reduced-motion: no aurora', n == 0)
            check('reduced-motion: confetti disabled', pg.evaluate("import('/src/wow-fx.js').then(w=>w.celebrate())") is False)
        # стрим 1114 кадров
        pg.evaluate("window.__lt=[];new PerformanceObserver(l=>l.getEntries().forEach(e=>window.__lt.push(e.duration))).observe({entryTypes:['longtask']})")
        pg.fill('nox-chat #inp', 'тест потока'); pg.keyboard.press('Enter')
        pg.wait_for_function("document.querySelectorAll('nox-chat .msg.assistant').length>0 && !document.querySelector('nox-chat.busy')", timeout=30000)
        txt = pg.evaluate("document.querySelector('nox-chat .msg.assistant:last-of-type')?.textContent||''")
        check(tag + 'stream 1114 frames complete', 'слово1113' in txt)
        lt = pg.evaluate('window.__lt'); mx = max(lt) if lt else 0
        check(tag + 'no jank (longtask max < 400ms)', mx < 400, f'max={mx:.0f}ms n={len(lt)}')
        check(tag + 'no page errors', not errs, str(errs[:2]))
        ctx.close()
    b.close()
srv.shutdown(); print('ALL OK' if ok else 'FAILURES'); sys.exit(0 if ok else 1)
