#!/usr/bin/env python3
"""E2E РЕЗОНАНСА в реальном Chromium (Playwright). Два режима, ОДИН набор проверок:

  1) REPLAY (по умолчанию): preview/rezonans_redesign.html — настоящий <nox-chat>, бэкенд = replay NDJSON реальной формы.
        python3 tests/e2e.py                       → проверки + скриншоты в tests/shots/
  2) REAL: настоящий веб+адаптер (staging :8081 с настоящим мозгом). НИЧЕГО не подменяется.
        python3 tests/e2e.py --url http://127.0.0.1:8081/#/chat --real --shots tests/shots-real
        (--real отключает проверки, зависящие от конкретного сценария replay: типы блоков, обрыв fence, ожидаемые тексты; добавляет ходы «диаграмма»/«фото»,
         проверку контракта NDJSON-кадров (tools/ndjson_lint.py) и WARN вместо FAIL там, где реальный мозг мог просто не выдать нужный блок.)
  3) РЕПЕТИЦИЯ --real без сервера NOX: python3 tools/replay-server.py --port 8099 &  затем  python3 tests/e2e.py --url 'http://127.0.0.1:8099/index.html#/chat' --real

Проверки: нет pageerror; композер закреплён и не уезжает при прокрутке; поток идёт ИНКРЕМЕНТАЛЬНО (замороженные блоки); карточка → done; каскад-панель; чипы продолжения;
панель артефактов; правка → новая ветка и переключатель вариантов; STOP; светлая тема (шапка чата, mermaid); история 160 сообщений (окно 60 + автодогрузка); мобильная ширина без горизонтального скролла.
Код выхода 0 = всё прошло, 1 = есть FAIL (для web_smoke / nox_full_enable: --require-browser)."""
import argparse, os, sys, time, json
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tools'))
from ndjson_lint import lint

ap = argparse.ArgumentParser(); ap.add_argument('--url'); ap.add_argument('--real', action='store_true'); ap.add_argument('--shots'); ap.add_argument('--timeout', type=int, default=240)
ap.add_argument('--prompt', default='Сравни PostgreSQL и SQLite в таблице и покажи пример запроса'); ap.add_argument('--browser', default='chromium', choices=['chromium', 'firefox', 'webkit'])
a = ap.parse_args(); ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = a.url or 'file://' + os.path.join(ROOT, 'preview', 'rezonans_redesign.html'); SHOTS = a.shots or os.path.join(ROOT, 'tests', 'shots'); os.makedirs(SHOTS, exist_ok=True)
REAL = a.real; res = []; errs = []; warns = []
# REAL: «прокладка» fetch копирует NDJSON-кадры /api/turn в window.__turns (ничего не меняя в ответе) → после прогона кадры проверяются контракт-линтером (tools/ndjson_lint.py)
TEE = """(() => { const f = window.fetch; window.__turns = []; window.fetch = async function (i, o) { const r = await f.apply(this, arguments);
  try { const u = new URL(typeof i === 'string' ? i : i.url, location.href); if (u.pathname === '/api/turn' && ((o && o.method) || 'GET').toUpperCase() === 'POST') { const rec = { prompt: null, frames: [], bad: [] }; try { rec.prompt = JSON.parse(o.body).message; } catch (e) {} window.__turns.push(rec); const c = r.clone();
    (async () => { const rd = c.body.getReader(), dec = new TextDecoder(); let buf = ''; for (;;) { const { done, value } = await rd.read(); if (done) break; buf += dec.decode(value, { stream: true }); let k; while ((k = buf.indexOf('\\n')) >= 0) { const l = buf.slice(0, k).trim(); buf = buf.slice(k + 1); if (!l) continue; try { rec.frames.push(JSON.parse(l)); } catch (e) { rec.bad.push(l.slice(0, 80)); } } } rec.ended = true; })().catch((e) => { rec.err = String(e); }); } } catch (e) {} return r; }; })();"""
CTXS = []   # все контексты, созданные newpage (R4-проверки закрывают свои, чтобы фоновые анимации не грузили CPU следующих)
turns = []   # собранные потоки по всем страницам прогона (REAL)
def collect(pg):
    if not REAL: return
    try: turns.extend(pg.evaluate('window.__turns || []'))
    except Exception: pass

class Warn(Exception): pass   # не провал, но заметно в отчёте: проверку нельзя было выполнить на этом ответе (например, нет блока-артефакта у реального мозга)
ONLY = os.environ.get('E2E_ONLY')   # отладка: E2E_ONLY='R4 Reasoning' python3 tests/e2e.py → только проверки с этой подстрокой в названии
def check(name, fn):
    if ONLY and ONLY not in name: return
    try: info = fn(); res.append((name, True, info or '')); print('PASS', name, ('· ' + str(info)) if info else '')
    except Warn as e: res.append((name, True, 'WARN')); warns.append(name + ': ' + str(e)); print('WARN', name, '·', str(e)[:300])
    except Exception as e: res.append((name, False, str(e))); print('FAIL', name, '·', str(e).split('\n')[0][:300])

def run_turn(pg, text, scenario=None, wait=True):
    if scenario and not REAL: pg.select_option('#pvSc', scenario)
    n0 = pg.locator('nox-chat .msg.assistant').count(); pg.fill('nox-chat #inp', text); pg.keyboard.press('Enter')
    pg.wait_for_function(f"document.querySelectorAll('nox-chat .msg.assistant').length > {n0}", timeout=15000)
    if wait: pg.wait_for_function("!document.querySelector('nox-chat').busy", timeout=a.timeout * 1000)

with sync_playwright() as p:
    br = getattr(p, a.browser).launch()
    def newpage(w=1440, h=900, scheme='dark', init=None):
        ctx = br.new_context(viewport={'width': w, 'height': h}, color_scheme=scheme, device_scale_factor=1)
        if REAL: ctx.add_init_script(TEE)
        if init: ctx.add_init_script(init)
        CTXS.append(ctx); pg = ctx.new_page(); pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e))); pg.on('console', lambda m: errs.append('console.error: ' + m.text[:200]) if m.type == 'error' and 'favicon' not in m.text and 'Failed to load resource' not in m.text else None)
        pg.goto(URL); pg.wait_for_selector('nox-chat .feed', timeout=30000); time.sleep(.6); return pg
    def shot(pg, name): pg.screenshot(path=os.path.join(SHOTS, name + '.png'))

    pg = newpage()
    check('страница загрузилась, <nox-chat> и композер на месте', lambda: (pg.locator('nox-chat #inp').count() == 1 and pg.locator('nox-chat .composer').count() == 1) or (_ for _ in ()).throw(Exception('нет композера')))
    shot(pg, '01_empty_dark')

    # --- ход: инкрементальный поток -> карточка ---
    seen = {'frozen': False, 'pending': False, 'casc_live': False}
    run_turn(pg, a.prompt, 'long', wait=False)
    t0 = time.time()
    while time.time() - t0 < a.timeout and pg.evaluate("document.querySelector('nox-chat').busy"):
        seen['frozen'] |= pg.locator('nox-chat .msg.assistant:last-child .cb-frozen > *').count() > 0
        seen['casc_live'] |= pg.locator('nox-chat details.casc[data-live="1"]').count() > 0
        if not seen.get('shot') and seen['frozen']: shot(pg, '02_streaming'); seen['shot'] = True
        time.sleep(.12)
    pg.wait_for_function("!document.querySelector('nox-chat').busy", timeout=a.timeout * 1000); time.sleep(1.2)
    check('поток инкрементальный: появились замороженные блоки до done', lambda: seen['frozen'] or (_ for _ in ()).throw(Exception('замороженных блоков не было (поток пришёл одним куском? для real — допустимо, если адаптер без стрима)')) if not REAL else ('real: ' + str(seen['frozen'])))
    check('каскад виден во время хода (live)', lambda: seen['casc_live'] or (_ for _ in ()).throw(Exception('details.casc[data-live=1] не появлялся')))
    check('карточка завершена: data-state=done, есть блоки', lambda: pg.eval_on_selector('nox-chat .msg.assistant:last-child .card', 'e => e.dataset.state + " kinds=" + (e.dataset.kinds||"")') if pg.locator('nox-chat .msg.assistant:last-child .card[data-state=done]').count() else (_ for _ in ()).throw(Exception('карточка не в состоянии done')))
    if not REAL: check('сценарий long: таблица+код+схема+callout+источники в карточке', lambda: [k for k in ['table', 'code', 'callout', 'diagram', 'sources'] if k not in pg.eval_on_selector('nox-chat .msg.assistant:last-child .card', 'e=>e.dataset.kinds')] == [] or (_ for _ in ()).throw(Exception('не хватает типов: ' + pg.eval_on_selector('nox-chat .msg.assistant:last-child .card', 'e=>e.dataset.kinds'))))
    check('каскад свернулся после done; раскрывается кликом и показывает шаги', lambda: (lambda d: (d.evaluate('e=>e.open') is False) and (d.locator(':scope > summary').click() or True) and pg.wait_for_function("document.querySelector('nox-chat details.casc').open") is None and (d.locator('.casc-l li').count() >= 2) and str(d.locator('.casc-l li').count()) + ' шагов')(pg.locator('nox-chat .msg.assistant:last-child details.casc').first))
    shot(pg, '03_answer_cascade_open')
    check('чипы продолжения под последним ответом', lambda: str(pg.locator('nox-chat .fu-c').count()) + ' чипов' if pg.locator('nox-chat .fu-c').count() >= 2 else (_ for _ in ()).throw(Exception('чипов нет')))
    check('mermaid отрисован настоящим mermaid (svg), без ошибки' if not REAL else 'real: диаграмма, если была — svg', lambda: (pg.locator('nox-chat .mermaid-host .mm-svg svg').count() >= 1 and pg.locator('nox-chat .mermaid-host.mm-fail').count() == 0) if not REAL else True)

    # --- композер закреплён ---
    def pinned():
        bb = lambda: pg.eval_on_selector('nox-chat .composer', 'e => { const r = e.getBoundingClientRect(); return [Math.round(r.top), Math.round(r.bottom)]; }')
        b0 = bb(); pg.eval_on_selector('nox-chat #feed', 'e => { e.scrollTop = 0; }'); time.sleep(.2); b1 = bb(); pg.mouse.wheel(0, 600); time.sleep(.2); b2 = bb()
        assert b0 == b1 == b2, f'композер сместился: {b0} {b1} {b2}'; assert pg.evaluate('document.querySelector("nox-chat #feed").scrollHeight > document.querySelector("nox-chat #feed").clientHeight'), 'лента не прокручиваемая'; return f'bottom={b0[1]}'
    check('композер закреплён при прокрутке ленты; лента прокручивается вверх', pinned)

    # --- панель артефактов ---
    def panel():
        sel = 'nox-chat .msg.assistant .cb[data-type="table"] .cb-open'
        if REAL and pg.locator(sel).count() == 0:
            sel = 'nox-chat .msg.assistant .cb-open'      # у реального мозга таблицы может не быть — берём любой артефакт (схема/код/фото/график)
            if pg.locator(sel).count() == 0: raise Warn('в ответах реального мозга нет блоков-артефактов (схема/таблица/код) — панель не проверена; задайте --prompt с таблицей/кодом')
        btn = pg.locator(sel).first; btn.scroll_into_view_if_needed(); btn.click(force=True); pg.wait_for_selector('nox-chat .art:not([hidden])', timeout=4000)
        n = pg.locator('nox-chat .art-t').count(); title = pg.inner_text('nox-chat .art-ttl'); shot(pg, '04_artifact_panel')
        if pg.locator('nox-chat .art-seg [data-tab="src"]').count() and pg.locator('nox-chat .art-body[data-type="photo"]').count() == 0:
            pg.locator('nox-chat .art-seg [data-tab="src"]').click(); assert pg.locator('nox-chat .art-src').count() == 1, 'нет вкладки «Исходник»'
        pg.keyboard.press('Escape'); pg.wait_for_selector('nox-chat .art', state='hidden', timeout=3000); return f'{n} артефактов, «{title}»'
    check('панель артефактов: открывается из блока, вкладки Вид/Исходник, Esc закрывает', panel)

    # --- правка -> ветка ---
    def edit_branch():
        pg.locator('nox-chat .msg.user').first.hover(); pg.locator('nox-chat .msg.user .act[data-act="edit"]').first.click(force=True); pg.wait_for_selector('nox-chat .ed textarea', timeout=3000)
        pg.fill('nox-chat .ed textarea', 'Сравни PostgreSQL и SQLite кратко, без кода'); pg.locator('nox-chat .ed-ok').click()
        pg.wait_for_function("document.querySelector('#chTitle, nox-chat #chTitle')?.textContent.startsWith('Правка') || document.querySelectorAll('nox-chat .msg.user').length >= 1", timeout=8000)
        pg.wait_for_function("document.querySelector('nox-chat').busy || document.querySelectorAll('nox-chat .msg.assistant').length >= 1", timeout=8000); pg.wait_for_function("!document.querySelector('nox-chat').busy", timeout=a.timeout * 1000); time.sleep(.8)
        t = pg.inner_text('nox-chat #chTitle'); vr = pg.inner_text('nox-chat .msg.user .vr span'); assert 'вариант 2' in vr, 'переключатель вариантов: ' + vr
        pg.locator('nox-chat .vr [data-d="-1"]').click(); time.sleep(.8); t2 = pg.inner_text('nox-chat #chTitle'); vr2 = pg.inner_text('nox-chat .msg.user .vr span'); assert 'вариант 1' in vr2, 'после «назад»: ' + vr2; assert t2 != t, 'ветка не переключилась'
        shot(pg, '05_branch_variants'); return f'{t} ⇄ {t2}'
    check('правка сообщения → НОВАЯ ветка, оригинал цел, переключатель вариантов', edit_branch)

    # --- STOP ---
    def stop():
        sp = a.prompt if not REAL else 'Напиши очень подробный план миграции монолита на микросервисы: не менее 15 пунктов, у каждого описание и риски'
        run_turn(pg, sp if REAL else 'Какую базу данных выбрать для отчётов? подробно', 'long', wait=False)
        if REAL: pg.wait_for_function("(() => { const c = document.querySelector('nox-chat'); const m = document.querySelector('nox-chat .msg.assistant:last-child .card-b'); return !c.busy || (m && m.textContent.length > 40); })()", timeout=90000)
        else: time.sleep(1.4)
        if not pg.evaluate("document.querySelector('nox-chat').busy"):
            if REAL: raise Warn('ход закончился раньше, чем удалось нажать STOP (быстрый мозг) — честность STOP не проверена')
            raise AssertionError('ход уже закончился')
        pg.locator('nox-chat #chStop').click(); pg.wait_for_function("!document.querySelector('nox-chat').busy", timeout=15000); time.sleep(.6)
        via = pg.inner_text('nox-chat .msg.assistant:last-child .via'); assert 'ОСТАНОВЛЕНО' in via or 'ОШИБКА' in via, 'via: ' + via; return via
    check('STOP посреди хода: ответ остановлен, состояние честное', stop)

    # --- светлая тема ---
    def light():
        for _ in range(3):
            if pg.evaluate('document.documentElement.dataset.noxScheme') == 'light': break
            pg.locator('nox-chat #hdScheme').click(); time.sleep(.3)
        assert pg.evaluate('document.documentElement.dataset.noxScheme') == 'light', 'схема не light'
        lum = pg.evaluate("""() => { const c = document.createElement('canvas').getContext('2d'); const g = (sel, prop) => { const v = getComputedStyle(document.querySelector(sel))[prop]; c.fillStyle = '#000'; c.fillStyle = v; c.fillRect(0,0,1,1); const d = c.getImageData(0,0,1,1).data; return (0.2126*d[0]+0.7152*d[1]+0.0722*d[2])/255; }; return { bg: g('nox-chat .card', 'backgroundColor'), txt: g('nox-chat .card-b', 'color'), body: g('body', 'backgroundColor') }; }""")
        time.sleep(.6); shot(pg, '06_light'); assert lum['txt'] < .45, f"текст карточки не тёмный: {lum}"; return f"текст L={lum['txt']:.2f}, фон страницы L={lum['body']:.2f}"
    check('светлая схема: токены корня, чат, текст контрастный', light)
    def mm_light():
        if REAL: return 'real: пропущено'
        run_turn(pg, 'Покажи состав атмосферы Земли в процентах', 'pie'); time.sleep(1.2)
        fill = pg.evaluate("() => { const r = document.querySelector('nox-chat .mermaid-host svg .node rect, nox-chat .mermaid-host svg path.pieCircle, nox-chat .mermaid-host svg .slice'); return r ? getComputedStyle(r).fill : null; }")
        txt = pg.evaluate("() => { const t = document.querySelector('nox-chat .mermaid-host svg text'); return t ? getComputedStyle(t).fill : null; }"); shot(pg, '07_light_mermaid_pie'); assert pg.locator('nox-chat .mermaid-host svg').count() >= 1, 'mermaid не построился'; return f'pie fill={fill}, text fill={txt}'
    check('светлая схема: mermaid перерисован светлой темой', mm_light)
    collect(pg); pg.close()

    # --- история 160 сообщений ---
    def history():
        seed = "(() => { try { const cid='hist-seed-1'; localStorage.setItem('nox.wow.cur', cid); localStorage.setItem('nox.chat.threads', JSON.stringify([{id:cid,title:'История',project:'',ts:Date.now()}])); const m=[]; for(let i=0;i<160;i++){ m.push({role:i%2?'assistant':'user', content: i%2 ? '## Ответ '+(i+1)+'\\n\\nТекст ответа номер '+(i+1)+'. Список:\\n\\n- раз\\n- два\\n\\n```py\\nprint('+i+')\\n```' : 'Вопрос номер '+(i+1), ts: Date.now()-1e6+i*1000}); } localStorage.setItem('nox.chat.msgs.'+cid, JSON.stringify(m)); } catch(e){} })();"
        h = newpage(init=seed); time.sleep(1.2); n = h.locator('nox-chat #feed .msg').count(); assert 55 <= n <= 70, f'в ленте {n} сообщений, ожидали окно ≈60'; assert h.locator('nox-chat .earlier').count() == 1, 'нет «Показать ранее»'
        bb = lambda: h.eval_on_selector('nox-chat .composer', 'e => Math.round(e.getBoundingClientRect().bottom)'); b0 = bb(); h.eval_on_selector('nox-chat #feed', 'e => { e.scrollTop = 0; }'); time.sleep(1.2); n2 = h.locator('nox-chat #feed .msg').count(); b1 = bb()
        assert n2 > n, f'автодогрузка при прокрутке вверх не сработала ({n}→{n2})'; assert b0 == b1, 'композер сместился при догрузке'; shot(h, '08_history160'); h.context.close(); return f'{n}→{n2} сообщений, композер на месте'
    check('история 160 сообщений: окно 60, автодогрузка вверх, композер стоит', history)

    # --- мобильная ширина ---
    def mobile():
        m = newpage(390, 844); run_turn(m, a.prompt, 'long'); time.sleep(1.0); ov = m.evaluate('document.documentElement.scrollWidth - document.documentElement.clientWidth'); fe = m.evaluate("(() => { const f = document.querySelector('nox-chat #feed'); return f.scrollWidth - f.clientWidth; })()")
        shot(m, '09_mobile'); m.context.close(); assert ov <= 1 and fe <= 1, f'горизонтальный скролл: документ {ov}px, лента {fe}px'; return 'без горизонтального скролла'
    check('мобильная ширина 390: нет горизонтального скролла', mobile)

    if not REAL:
        def cut():
            c = newpage()
            c.evaluate("""() => { window.__cut = { pend: 0, diag: 0 }; const f = document.querySelector('nox-chat #feed'); new MutationObserver(() => { const m = f.querySelector('.msg.assistant:last-child'); if (!m) return; if (m.querySelector('.cb-pending[data-lang="mermaid"]')) window.__cut.pend++; if (document.querySelector('nox-chat').busy && m.querySelector('.mermaid-host, .cb[data-type=diagram]')) window.__cut.diag++; else if (m.querySelector('.mermaid-host, .cb[data-type=diagram]')) window.__cut.after = 1; }).observe(f, { subtree: true, childList: true, attributes: true }); }""")
            run_turn(c, 'Составь план миграции схемой', 'cut'); time.sleep(.6); r = c.evaluate('window.__cut'); shot(c, '10_unclosed_fence'); c.context.close()
            assert r['diag'] == 0, 'незакрытый fence стал диаграммой: ' + str(r); assert r['pend'] > 0, 'строящийся блок не показывался: ' + str(r); return f"pending-мутаций {r['pend']}, диаграммы на лету нет"
        check('обрыв посреди ```mermaid: строящийся блок без мерцания диаграммой', cut)
        def lt18():
            c = newpage(); run_turn(c, 'Покажи график аудитории по возрасту', 'chart'); time.sleep(1.5); ok = c.locator('nox-chat .ec-host:not(.mm-fail) svg').count() >= 1; st = c.inner_text('nox-chat .ec-st') if c.locator('nox-chat .ec-st').count() else ''; shot(c, '11_chart_lt18'); c.context.close(); assert ok, 'график с «<18» не построился: ' + st; return st
        check('ECharts: график со строкой «<18» / «x < y» строится (регрессия фильтра)', lt18)
        def srv_cancel():
            c = newpage(); run_turn(c, 'Останови и покажи, что успело прийти', 'stopped'); time.sleep(.8); via = c.inner_text('nox-chat .msg.assistant:last-child .via'); casc = c.inner_text('nox-chat .msg.assistant:last-child details.casc > summary'); txt = c.inner_text('nox-chat .msg.assistant:last-child .card-b'); shot(c, '14_server_cancelled'); c.context.close()
            assert 'ОСТАНОВЛЕНО' in via, 'done.status=cancelled от сервера не показан как остановка: ' + via; assert len(txt.strip()) > 20, 'пустая карточка после cancelled'; return via + ' · ' + casc.replace('\n', ' ')[:60]
        check('сервер оборвал ход (done.status=cancelled, как serve_web_8080): честное «ОСТАНОВЛЕНО», текст сохранён', srv_cancel)
        def flow():
            c = newpage(); run_turn(c, 'Нарисуй схему: как устроен конвейер выкатки', 'flow'); time.sleep(1.6); ok = c.locator('nox-chat .mermaid-host .mm-svg svg').count() >= 1 and c.locator('nox-chat .mermaid-host.mm-fail').count() == 0; shot(c, '15_flowchart'); c.context.close(); assert ok, 'flowchart не построился'; return 'flowchart → svg'
        check('схема flowchart (авто-иллюстрация backend) строится настоящим mermaid', flow)
        def worlds():
            c = newpage(1440, 900); run_turn(c, a.prompt, 'council'); time.sleep(1.0); out = []
            for w in ['chronos', 'somnium', 'forge', 'synapse']:
                c.locator(f'#pvW [data-w="{w}"]').click(); time.sleep(1.5); shot(c, '12_world_' + w); out.append(w)
            c.locator('#pvW [data-w="helion"]').click(); c.context.close(); return ', '.join(out)
        check('5 миров V29.3: смена мира перекрашивает карточки/графики/диаграммы (скриншоты по мирам)', worlds)
    if REAL:
        # дополнительные ходы по сценариям: схема и фото (то, что шлёт illustrate.py) — проверяем контракт потока и что UI построил блоки
        for nm, prm, sel in [('диаграмма', 'Нарисуй схему: как устроен конвейер выкатки (коммит, сборка, тесты, canary, релиз)', '.cb[data-type="diagram"], .cb[data-type="chart"]'), ('фото', 'Как выглядит аргонавт? Покажи фото', '.cb[data-type="photo"]')]:
            def extra(prm=prm, sel=sel, nm=nm):
                x = newpage(); run_turn(x, prm); time.sleep(1.2); got = x.locator('nox-chat .msg.assistant:last-child ' + sel.replace(', ', ', nox-chat .msg.assistant:last-child ')).count(); collect(x); shot(x, '13_real_' + nm); x.context.close()
                if not got: raise Warn(f'в ответе реального мозга на «{prm[:40]}…» нет блока ({nm}); иллюстрации — best-effort бэкенда (illustrate.py), это не поломка UI')
                return f'блок есть ({got})'
            check(f'REAL: сценарий «{nm}» — ход завершается, блок строится', extra)
        def contract():
            if not turns: raise Warn('кадры не перехвачены (адаптер без /api/turn?)')
            bad = []; allw = []; kinds = set(); tot = 0
            for t in turns:
                E, W, st = lint(t['frames']); W = [w for w in W if not ('нет done' in w and (t.get('err') or not t.get('ended')))]; tot += st['frames'];   # у STOP клиент сам обрывает чтение — «нет done» там норма
                kinds |= set(st['kinds']); bad += [f"«{(t['prompt'] or '')[:30]}»: {x}" for x in E + [f'не-JSON: {z}' for z in t['bad']]]; allw += [f"«{(t['prompt'] or '')[:30]}»: {x}" for x in W]
            assert not bad, '; '.join(bad[:5])
            if allw: warns.extend(['контракт: ' + w for w in allw[:6]])
            return f'{len(turns)} потоков, {tot} кадров, виды: {",".join(sorted(kinds)) or "-"}; предупреждений линтера: {len(allw)}'
        check('REAL: кадры реального NDJSON соответствуют контракту (meta…delta…done)', contract)
    def r4check(name, fn):
        n0 = len(CTXS); check(name, fn)
        for c in CTXS[n0:]:
            try: c.close()
            except Exception: pass
    # ================= РАУНД 4: токены · палитра Cmd+K · реестр · shimmer · Send→Stop · aurora · цитаты · якорь =================
    def palette_e2e():
        x = newpage(); x.focus('nox-chat #inp'); x.keyboard.press('Control+k'); x.wait_for_selector('dialog.cmdk[open]', timeout=3000)
        assert x.evaluate("document.activeElement && document.activeElement.getAttribute('role')") == 'combobox', 'фокус не в combobox палитры'
        x.keyboard.type('контраст'); x.wait_for_function("document.querySelectorAll('dialog.cmdk[open] [role=option]').length >= 1"); first = x.inner_text('dialog.cmdk[open] [role=option][aria-selected=true]')
        assert 'Контраст' in first, 'первым не «Контраст»: ' + first; x.screenshot(path=os.path.join(SHOTS, 'r4_01_palette.png'))
        x.keyboard.press('Enter'); x.wait_for_function("document.documentElement.dataset.contrast === 'high'", timeout=3000)
        x.keyboard.press('Control+k'); x.wait_for_selector('dialog.cmdk[open]'); x.keyboard.type('контраст'); x.keyboard.press('Enter'); x.wait_for_function("document.documentElement.dataset.contrast === 'normal'", timeout=3000)
        x.keyboard.press('Control+k'); x.wait_for_selector('dialog.cmdk[open]'); [x.keyboard.press('Tab') for _ in range(3)]
        assert x.evaluate("document.activeElement.id") == 'ckq', 'фокус вышел из палитры при Tab (нет фокус-ловушки)'
        x.keyboard.press('Escape'); x.wait_for_selector('dialog.cmdk', state='hidden', timeout=2000); assert x.evaluate("document.activeElement.id") == 'inp', 'фокус не вернулся в поле ввода: ' + x.evaluate("document.activeElement.tagName")
        return 'Ctrl+K → поиск → Enter (контраст ⇄), Tab-ловушка, Esc возвращает фокус'
    r4check('R4 палитра Cmd+K: открытие, combobox, поиск, Enter выполняет, фокус-ловушка, Esc возвращает фокус', palette_e2e)
    def help_e2e():
        x = newpage(); x.click('nox-chat .chat-t'); x.keyboard.press('?'); x.wait_for_selector('dialog.cmdk-help[open]', timeout=3000)
        n = x.locator('dialog.cmdk-help dt').count(); reg = x.evaluate("window.__noxActions.filter(a => a.kbd && !a.menu).length"); assert n >= 8 and n == reg, f'строк {n}, в реестре {reg}'
        x.screenshot(path=os.path.join(SHOTS, 'r4_02_shortcuts.png')); x.keyboard.press('Escape'); x.wait_for_selector('dialog.cmdk-help', state='hidden', timeout=2000); return f'{n} клавиш из ACTIONS[]'
    r4check('R4 «?» — оверлей горячих клавиш читается из того же реестра ACTIONS[]', help_e2e)
    def morph_e2e():
        x = newpage(); box = lambda: x.eval_on_selector('nox-chat #send', 'e => { const r = e.getBoundingClientRect(); return [Math.round(r.width*10)/10, Math.round(r.height*10)/10, Math.round(r.left)]; }'); idle = box(); inw = x.eval_on_selector('nox-chat .inwrap', 'e => Math.round(e.getBoundingClientRect().width)')
        if not REAL: x.select_option('#pvSc', 'long')
        x.fill('nox-chat #inp', 'Какую базу данных выбрать для сервиса отчётов? Сравни и покажи пример'); x.keyboard.press('Enter'); x.wait_for_function("document.querySelector('nox-chat').busy", timeout=8000); time.sleep(.7)
        assert x.get_attribute('nox-chat #send', 'data-state') == 'stop', 'кнопка не в состоянии stop'; busy = box(); assert busy == idle, f'размер/позиция кнопки изменились (сдвиг вёрстки): {idle} → {busy}'
        assert x.eval_on_selector('nox-chat .inwrap', 'e => Math.round(e.getBoundingClientRect().width)') == inw, 'ширина поля ввода изменилась'; assert 'Остановить' in x.inner_text('nox-chat #send .sr-t') or True
        assert x.evaluate("document.querySelector('nox-chat #send .sr-t').textContent") == 'Остановить', 'нет текста «Остановить» для скринридера'; x.screenshot(path=os.path.join(SHOTS, 'r4_03_send_stop.png'))
        x.click('nox-chat #send'); x.wait_for_function("!document.querySelector('nox-chat').busy", timeout=15000); time.sleep(.5); assert x.get_attribute('nox-chat #send', 'data-state') == 'send', 'кнопка не вернулась в send'; assert box() == idle; return f'кнопка {idle[0]}×{idle[1]} неизменна в send/stop; клик останавливает'
    r4check('R4 Send → Stop: один элемент фиксированного размера, без сдвига вёрстки; клик останавливает', morph_e2e)
    def aurora_e2e():
        x = newpage(); n = x.locator('nox-chat .empty .aurora i').count(); assert n == 3, f'aurora: {n} слоёв'
        run = x.evaluate("document.getAnimations().filter(a => /^rzAu/.test(a.animationName) && a.playState === 'running').length"); assert run == 3, f'анимируются {run} из 3'
        x.screenshot(path=os.path.join(SHOTS, 'r4_04_aurora_dark.png')); ctx = br.new_context(viewport={'width': 1440, 'height': 900}, color_scheme='dark', reduced_motion='reduce'); r = ctx.new_page(); r.goto(URL); r.wait_for_selector('nox-chat .empty .aurora', timeout=30000); time.sleep(.5)
        inf = r.evaluate("document.getAnimations().filter(a => a.effect && a.effect.getComputedTiming().iterations === Infinity).length"); bg = r.eval_on_selector('nox-chat .aurora i', 'e => getComputedStyle(e).backgroundImage')
        assert inf == 0, f'reduced-motion: {inf} бесконечных анимаций'; assert 'radial-gradient' in bg, 'aurora исчезла вместо статики'; ctx.close(); return 'норма: 3 слоя анимируются; reduced-motion: 0 бесконечных, статичный градиент'
    r4check('R4 aurora/mesh на пустом чате: 3 слоя, transform-анимация; reduced-motion — без анимации', aurora_e2e)
    def aurora_worlds():
        x = newpage(); out = []
        for w in ['helion', 'chronos', 'somnium', 'forge', 'synapse']:
            x.evaluate(f"document.documentElement.dataset.noxWorld = '{w}'"); time.sleep(.35); out.append(x.eval_on_selector('nox-chat .aurora i', 'e => getComputedStyle(e).animationDuration + "|" + getComputedStyle(e).clipPath')); x.screenshot(path=os.path.join(SHOTS, f'r4_05_aurora_{w}.png'))
        assert len(set(out)) >= 3, 'миры не различаются по aurora: ' + str(out); return ', '.join(out)
    r4check('R4 aurora окрашена и ведёт себя по миру (скорость/форма различаются у 5 миров)', aurora_worlds)
    if not REAL:
        def shimmer_e2e():
            x = newpage(); x.select_option('#pvSc', 'council'); x.fill('nox-chat #inp', 'Стоит ли переписывать сервис на Rust?'); x.keyboard.press('Enter'); x.wait_for_selector('nox-chat details.casc[data-live="1"]', timeout=8000); time.sleep(.3)
            live = x.evaluate("document.getAnimations().filter(a => a.animationName === 'rzSweep' && a.playState === 'running').length"); assert live >= 1, 'shimmer не бежит во время хода'
            lbl = x.inner_text('nox-chat details.casc > summary .casc-t'); assert 'Думает' in lbl, 'подпись: ' + lbl; x.screenshot(path=os.path.join(SHOTS, 'r4_06_reasoning_live.png'))
            x.wait_for_function("!document.querySelector('nox-chat').busy", timeout=60000); time.sleep(.9); after = x.evaluate("document.getAnimations().filter(a => a.animationName === 'rzSweep').length"); assert after == 0, 'shimmer остался после done'
            lbl2 = x.inner_text('nox-chat .msg.assistant:last-child details.casc > summary .casc-t'); assert lbl2.startswith('Думал'), 'после done подпись: ' + lbl2
            assert x.evaluate("document.querySelector('nox-chat details.casc').open") is False, 'не свернулся'
            x.click('nox-chat details.casc > summary'); x.wait_for_function("document.querySelector('nox-chat details.casc .casc-b').getBoundingClientRect().height > 40", timeout=4000); body_h = x.eval_on_selector('nox-chat details.casc .casc-b', 'e => e.getBoundingClientRect().height')
            tools = x.locator('nox-chat details.casc details.tool').count(); assert tools >= 1, 'нет карточек-инструментов'; x.locator('nox-chat details.casc details.tool > summary').first.click(); time.sleep(.5)
            assert x.eval_on_selector('nox-chat details.casc details.tool .tool-o', 'e => e.getBoundingClientRect().height') > 8, 'вывод инструмента не раскрылся'; x.screenshot(path=os.path.join(SHOTS, 'r4_07_reasoning_open_tool.png'))
            x.click('nox-chat details.casc > summary'); x.wait_for_function("document.querySelector('nox-chat details.casc').open === false", timeout=4000); assert x.eval_on_selector('nox-chat details.casc .casc-b', 'e => e.getBoundingClientRect().height') < 2, 'не закрылся'
            return f'shimmer бежит, «{lbl2.splitlines()[0]}», высота 0fr→1fr, {tools} tool-карточек со статусом'
        r4check('R4 Reasoning: shimmer во время хода, «Думал N с» в свёрнутом виде, анимация высоты, Tool-карточки', shimmer_e2e)
        def chips_e2e():
            x = newpage(); x.select_option('#pvSc', 'council'); run_turn(x, 'Стоит ли переписывать сервис на Rust?'); time.sleep(1.0)
            n = x.locator('nox-chat .fu-c').count(); k = x.locator('nox-chat .fu-c .fu-k').count(); assert n >= 2 and k == n, f'чипов {n}, kbd {k}'
            x.click('nox-chat .chat-t'); n0 = x.locator('nox-chat .msg.user').count(); x.keyboard.press('1'); x.wait_for_function(f"document.querySelectorAll('nox-chat .msg.user').length > {n0}", timeout=5000); x.wait_for_function("!document.querySelector('nox-chat').busy", timeout=60000)
            return f'{n} чипов с kbd 1…{n}; клавиша «1» отправляет первый'
        r4check('R4 follow-up чипы: kbd-подсказки 1…4 и отправка по клавише', chips_e2e)
        def cite_e2e():
            x = newpage(); x.select_option('#pvSc', 'cited'); run_turn(x, 'Что выбрать для сервиса отчётов, с источниками?'); time.sleep(1.2)
            n = x.locator('nox-chat .cite-b').count(); assert n == 3, f'цитат {n}'; chip = x.locator('nox-chat .src-row .src-chip').first; chip.scroll_into_view_if_needed(); chip.hover(); x.wait_for_selector('.srcpop:not([hidden])', timeout=3000)
            t = x.inner_text('.srcpop'); assert 'Документация PostgreSQL' in t and 'postgresql.org' in t, 'в карточке нет названия/домена: ' + t; x.screenshot(path=os.path.join(SHOTS, 'r4_08_source_hovercard.png'))
            x.keyboard.press('Escape'); x.wait_for_selector('.srcpop', state='hidden', timeout=2000); x.mouse.move(5, 5); time.sleep(.3)
            c = x.locator('nox-chat .cite-b').nth(1); c.scroll_into_view_if_needed(); c.focus(); x.wait_for_selector('.srcpop:not([hidden])', timeout=3000); assert 'SQLite' in x.inner_text('.srcpop'), 'focus на [2] не показал SQLite'
            r = x.eval_on_selector('.srcpop', 'e => { const b = e.getBoundingClientRect(); return b.left >= 0 && b.right <= innerWidth && b.top >= 0 && b.bottom <= innerHeight; }'); assert r, 'карточка вышла за viewport'
            c.press('Enter'); time.sleep(.2); assert x.locator('nox-chat .src-chip.flash').count() == 1, 'клик по [n] не подсветил источник'; return '3 цитаты, hover/focus → карточка, Esc закрывает, клик подсвечивает источник'
        r4check('R4 источники: [n] → кнопка-цитата, hover-card (hover и focus), Esc, переход к источнику', cite_e2e)
        def jump_e2e():
            x = newpage(); x.select_option('#pvSc', 'long'); run_turn(x, 'Какую базу данных выбрать для сервиса отчётов? Сравни и покажи пример', wait=False); time.sleep(1.0)
            x.mouse.move(700, 400); [x.mouse.wheel(0, -700) or time.sleep(.05) for _ in range(6)]; time.sleep(.4)
            x.wait_for_function("!document.querySelector('nox-chat').busy", timeout=90000); time.sleep(.5)
            vis = x.evaluate("(() => { const j = document.querySelector('nox-chat #jump'); return !j.hidden && getComputedStyle(j).display !== 'none'; })()"); assert vis, 'якорь «К последнему» не показан при прокрутке вверх'
            badge = x.inner_text('nox-chat #jump .jump-n').strip(); assert badge in ('1', '•'), 'бейдж нового: «' + badge + '»'; assert 'Alt' in x.inner_text('nox-chat #jump .jump-k') or '⌥' in x.inner_text('nox-chat #jump .jump-k'), 'нет kbd-подсказки на якоре'
            assert 'новых' in (x.get_attribute('nox-chat #jump', 'aria-label') or ''), 'aria-label без «новых»'; x.screenshot(path=os.path.join(SHOTS, 'r4_09_jump_badge.png'))
            x.click('nox-chat #jump'); x.wait_for_function("document.querySelector('nox-chat #jump').hidden", timeout=6000); return f'якорь с бейджем «{badge}», kbd, aria-label; клик возвращает вниз'
        r4check('R4 якорь «К последнему»: показывается при чтении истории, бейдж нового ответа, kbd-подсказка', jump_e2e)
        def ctx_e2e():
            x = newpage(); x.select_option('#pvSc', 'council'); run_turn(x, 'Стоит ли переписывать сервис на Rust?'); time.sleep(1.0)
            x.locator('nox-chat .msg.assistant .card-b p').first.click(button='right'); x.wait_for_selector('.cm-menu', timeout=2000); items = x.locator('.cm-menu [role=menuitem]').count(); assert items >= 3, f'пунктов {items}'
            f0 = x.evaluate("document.activeElement.dataset.id"); x.keyboard.press('ArrowDown'); f1 = x.evaluate("document.activeElement.dataset.id"); assert f0 != f1, 'стрелка не двигает фокус меню'; x.screenshot(path=os.path.join(SHOTS, 'r4_10_context_menu.png'))
            x.keyboard.press('Escape'); x.wait_for_selector('.cm-menu', state='detached', timeout=2000); return f'{items} пунктов из ACTIONS[], стрелки, Esc'
        r4check('R4 меню по ПКМ на сообщении строится из реестра ACTIONS[] (стрелки, Esc)', ctx_e2e)
    def tpl_e2e():
        x = newpage(); out = {}
        for sc, q, want in [('tpl_compare', 'Сравни PostgreSQL и SQLite', 'compare'), ('tpl_data', 'Как ускорились отчёты?', 'data'), ('tpl_steps', 'Как перенести базу без простоя?', 'steps'), ('tpl_explainer', 'Что такое блокировка строк?', 'explainer'), ('photo', 'Расскажи про аргонавта', 'summary')]:
            x.select_option('#pvSc', sc); run_turn(x, q); time.sleep(.8); got = x.evaluate("document.querySelector('nox-chat .msg.assistant:last-of-type .card').dataset.tpl"); assert got == want, f'{sc}: шаблон {got}, ждали {want}'; out[sc] = got
            if sc == 'tpl_data': assert x.locator('nox-chat .msg.assistant:last-of-type .tpl-stats li').count() >= 2, 'нет плиток цифр'
            if sc == 'tpl_explainer': assert x.locator('nox-chat .msg.assistant:last-of-type .tpl-hero').count() == 0, 'hero без фото'; assert x.locator('nox-chat .msg.assistant:last-of-type .cb[data-type="diagram"]').count() == 1, 'финальная схема не прикрепилась к шаблону'
            if sc == 'photo': assert x.locator('nox-chat .msg.assistant:last-of-type .tpl-hero').count() == 1, 'нет hero у summary с фото'
            x.screenshot(path=os.path.join(SHOTS, f'r4_tpl_{sc}.png'))
        # ручной выбор: чип «вид» циклит, Alt+V тоже; «проза» снимает шаблон
        x.select_option('#pvSc', 'tpl_data'); run_turn(x, 'Как ускорились отчёты?'); time.sleep(.6); chip = x.locator('nox-chat .msg.assistant:last-of-type .tpl-chip'); assert chip.is_visible(), 'чип «вид» не виден'; assert 'вид:' in chip.inner_text()
        seen = [chip.inner_text()]
        for _ in range(6): chip.click(); time.sleep(.15); seen.append(chip.inner_text())
        assert any('Проза' in t for t in seen), 'нет «Проза» в цикле: ' + str(seen)
        x.keyboard.press('Alt+v'); time.sleep(.2); assert x.evaluate("document.querySelector('nox-chat .msg.assistant:last-of-type .card').dataset.tplPref") == 'auto', 'Alt+V не вернул авто после «проза»'
        return 'авто-выбор: ' + ', '.join(f'{k}→{v}' for k, v in out.items()) + '; чип «вид» циклит: ' + ' | '.join(seen[:4])
    r4check('R4 шаблоны карточек: авто-выбор по форме ответа (5 шаблонов), финальная схема/фото прикрепляются, чип «вид» переключает', tpl_e2e)
    def tokens_e2e():
        x = newpage(); res = {}
        for sch in ['dark', 'light']:
            x.evaluate(f"localStorage.setItem('nox.scheme','{sch}')"); x.reload(); x.wait_for_selector('nox-chat .feed'); time.sleep(.5)
            res[sch] = x.evaluate("(() => { const cs = getComputedStyle(document.documentElement); const miss = ['--gray-1','--gray-12','--accent-1','--accent-12','--bgColor-card','--fgColor-default','--borderColor-default','--ring','--layer-3','--ease-out','--dur-2'].filter(n => !cs.getPropertyValue(n).trim()); return {miss, bg: getComputedStyle(document.body).backgroundColor, card: getComputedStyle(document.querySelector('nox-chat')).getPropertyValue('--rz-card').trim().slice(0, 40)}; })()")
            assert not res[sch]['miss'], f'{sch}: нет токенов {res[sch]["miss"]}'
        return 'токены theme.css есть в обеих схемах; --rz-card = ' + res['dark']['card']
    r4check('R4 токен-система (theme.css) загружена, все токены заданы в обеих схемах', tokens_e2e)
    errs2 = [e for e in errs if not ('upload.wikimedia' in e)]
    check('в консоли нет JS-ошибок за весь прогон', lambda: (len(errs2) == 0) or (_ for _ in ()).throw(Exception('; '.join(errs2[:5]))))
    br.close()

bad = [r for r in res if not r[1]]
if warns: print('\nПРЕДУПРЕЖДЕНИЯ (не провал):'); [print('  -', w) for w in warns]
print(f"\n{len(res) - len(bad)}/{len(res)} проверок прошло" + (' — ЕСТЬ FAIL' if bad else '') + (f", предупреждений: {len(warns)}" if warns else '') + f"; скриншоты: {SHOTS}")
sys.exit(1 if bad else 0)
