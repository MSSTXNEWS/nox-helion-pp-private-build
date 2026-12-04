#!/usr/bin/env python3
"""A11y РЕЗОНАНСА: axe-core 4.10.2 (vendor/axe, только для тестов) + собственный аудит контраста (oklch/градиенты) + клавиатура + reduced-motion.
  python3 tests/a11y.py [--browser chromium|firefox|webkit] [--url …#/chat --real]     exit 0 = нет нарушений
Проверки: axe (wcag2a/2aa/21aa/best-practice) на состояниях: пусто / ответ / панель артефактов / правка / мобильная; для тёмной и светлой схем;
контраст WCAG AA по всем 5 мирам × 2 схемы; клавиатура (Tab к композеру, Enter — отправить, открыть панель с клавиатуры, фокус возвращается, видимое кольцо фокуса);
prefers-reduced-motion: нет бесконечных анимаций; aria-live ленты не спамит при стриме."""
import argparse, os, sys, time
from playwright.sync_api import sync_playwright
ap = argparse.ArgumentParser(); ap.add_argument('--url'); ap.add_argument('--real', action='store_true'); ap.add_argument('--browser', default='chromium', choices=['chromium', 'firefox', 'webkit'])
a = ap.parse_args(); ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = a.url or 'file://' + os.path.join(ROOT, 'preview', 'rezonans_redesign.html')
AXE = open(os.path.join(ROOT, 'vendor', 'axe', 'axe.min.js'), encoding='utf-8').read(); CA = open(os.path.join(ROOT, 'tests', 'contrast-audit.js'), encoding='utf-8').read()
res = []
ONLY = os.environ.get('A11Y_ONLY')   # отладка: A11Y_ONLY='aurora' python3 tests/a11y.py
def check(name, fn):
    if ONLY and ONLY not in name: return
    try: info = fn(); res.append((name, True)); print('PASS', name, ('· ' + str(info)) if info else '')
    except Exception as e: res.append((name, False)); print('FAIL', name, '·', str(e)[:900])

AXE_OPTS = "{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','best-practice']},rules:{'color-contrast':{enabled:false},'region':{enabled:false},'landmark-one-main':{enabled:false},'page-has-heading-one':{enabled:false}}}"
def axe(pg, ctxsel='nox-chat'):
    r = pg.evaluate(f"axe.run({ctxsel!r}, {AXE_OPTS})"); out = []
    for v in r['violations']:
        for n in v['nodes']: out.append(f"{v['impact']} {v['id']} {n['target'][-1][:60]} :: {(n['any'] or n['all'] or n['none'] or [{'message': ''}])[0]['message'][:100]}")
    return out

with sync_playwright() as p:
    br = getattr(p, a.browser).launch()
    def newpage(scheme='dark', w=1440, h=900, reduced=None):
        ctx = br.new_context(viewport={'width': w, 'height': h}, color_scheme=scheme, reduced_motion=reduced or 'no-preference'); ctx.add_init_script(f"localStorage.setItem('nox.scheme','{scheme}')")
        pg = ctx.new_page(); pg.goto(URL); pg.wait_for_selector('nox-chat .feed', timeout=30000); time.sleep(.6); pg.add_script_tag(content=AXE); pg.add_script_tag(content=CA); return pg
    def ask(pg, text, sc='long'):
        if not a.real: pg.select_option('#pvSc', sc)
        pg.fill('nox-chat #inp', text); pg.keyboard.press('Enter'); pg.wait_for_function("document.querySelectorAll('nox-chat .msg.assistant').length>0", timeout=15000); pg.wait_for_function("!document.querySelector('nox-chat').busy", timeout=240000); time.sleep(1.0)

    for scheme in ['dark', 'light']:
        pg = newpage(scheme)
        check(f'axe [{scheme}] пустое состояние', lambda: (lambda v: (not v) or (_ for _ in ()).throw(Exception('\n  '.join(v))))(axe(pg)))
        ask(pg, 'Сравни PostgreSQL и SQLite в таблице и покажи пример запроса')
        check(f'axe [{scheme}] ответ-карточка (таблица, код, диаграмма, источники, каскад, чипы)', lambda: (lambda v: (not v) or (_ for _ in ()).throw(Exception('\n  '.join(v))))(axe(pg)))
        def panel_axe():
            b = pg.locator('nox-chat .msg.assistant .cb[data-type="table"] .cb-open').first; b.scroll_into_view_if_needed(); b.click(force=True); pg.wait_for_selector('nox-chat .art:not([hidden])', timeout=4000); time.sleep(.4)
            v = axe(pg); pg.keyboard.press('Escape'); assert not v, '\n  '.join(v)
        check(f'axe [{scheme}] панель артефактов открыта', panel_axe)
        def edit_axe():
            pg.locator('nox-chat .msg.user').first.hover(); pg.locator('nox-chat .msg.user .act[data-act="edit"]').first.click(force=True); pg.wait_for_selector('nox-chat .ed textarea', timeout=3000); v = axe(pg); pg.keyboard.press('Escape'); assert not v, '\n  '.join(v)
        check(f'axe [{scheme}] режим правки сообщения', edit_axe)
        pg.context.close()
    mp = newpage('dark', 390, 844); ask(mp, 'Сравни PostgreSQL и SQLite в таблице'); check('axe [mobile 390] ответ', lambda: (lambda v: (not v) or (_ for _ in ()).throw(Exception('\n  '.join(v))))(axe(mp))); mp.context.close()

    # контраст: 5 миров × 2 схемы
    for scheme in ['dark', 'light']:
        pg = newpage(scheme); ask(pg, 'Сравни PostgreSQL и SQLite в таблице и покажи пример запроса')
        def contrast():
            bad = []
            for w in ['helion', 'chronos', 'somnium', 'forge', 'synapse']:
                pg.evaluate(f"document.querySelector('#pvW [data-w={w}]').click()"); time.sleep(.45)
                for x in pg.evaluate("window.__contrastAudit('nox-chat')"): bad.append(f"{w}: {x['sel']} «{x['txt']}» {x['cr']}<{x['need']}")
            assert not bad, f'{len(bad)} нарушений контраста AA; примеры:\n  ' + '\n  '.join(sorted(set(bad))[:12]); return '5 миров × AA ок'
        check(f'контраст WCAG AA [{scheme}] во всех 5 мирах', contrast); pg.context.close()

    # R4: axe на новых поверхностях (палитра, «?», раскрытый каскад с tool-карточками, меню, hover-card) — диалоги лежат в <body>, поэтому контекст — сами элементы
    def surf_ctx(sel): return lambda: (lambda v: (not v) or (_ for _ in ()).throw(Exception('\n  '.join(v))))(axe(pg, sel))
    for scheme in ['dark', 'light']:
        pg = newpage(scheme)
        def pal():
            pg.focus('nox-chat #inp'); pg.keyboard.press('Control+k'); pg.wait_for_selector('dialog.cmdk[open]'); time.sleep(.4); v = axe(pg, 'dialog.cmdk[open]'); c = pg.evaluate("window.__contrastAudit('dialog.cmdk[open]')")
            pg.keyboard.type('тем'); time.sleep(.3); v += axe(pg, 'dialog.cmdk[open]'); c += pg.evaluate("window.__contrastAudit('dialog.cmdk[open]')"); pg.keyboard.press('Escape')
            assert not v, '\n  '.join(v); assert not c, 'контраст палитры: ' + '; '.join(f"{x['sel']} «{x['txt']}» {x['cr']}<{x['need']}" for x in c[:6]); return 'axe + контраст AA'
        check(f'axe+контраст [{scheme}] палитра Cmd+K (combobox/listbox, kbd-бейджи)', pal)
        def help_():
            pg.click('nox-chat .chat-t'); pg.keyboard.press('?'); pg.wait_for_selector('dialog.cmdk-help[open]'); time.sleep(.4); v = axe(pg, 'dialog.cmdk-help[open]'); c = pg.evaluate("window.__contrastAudit('dialog.cmdk-help[open]')"); pg.keyboard.press('Escape')
            assert not v, '\n  '.join(v); assert not c, 'контраст «?»: ' + '; '.join(f"{x['sel']} «{x['txt']}» {x['cr']}<{x['need']}" for x in c[:6]); return 'axe + контраст AA'
        check(f'axe+контраст [{scheme}] оверлей горячих клавиш «?»', help_)
        if not a.real:
            def casc():
                ask(pg, 'Стоит ли переписывать сервис на Rust?', 'council'); pg.click('nox-chat details.casc > summary'); pg.locator('nox-chat details.casc details.tool > summary').first.click(); time.sleep(.6)
                v = axe(pg, 'nox-chat details.casc'); c = pg.evaluate("window.__contrastAudit('nox-chat details.casc')"); assert not v, '\n  '.join(v); assert not c, 'контраст каскада: ' + '; '.join(f"{x['sel']} «{x['txt']}» {x['cr']}<{x['need']}" for x in c[:6]); return 'axe + контраст AA'
            check(f'axe+контраст [{scheme}] каскад раскрыт (Reasoning + Tool-карточки со статусами)', casc)
            def cite():
                ask(pg, 'Что выбрать для сервиса отчётов, с источниками?', 'cited'); pg.locator('nox-chat .cite-b').first.scroll_into_view_if_needed(); pg.locator('nox-chat .cite-b').first.focus(); pg.wait_for_selector('.srcpop:not([hidden])'); time.sleep(.4)
                v = axe(pg, '.srcpop') + axe(pg, 'nox-chat .msg.assistant:last-child'); c = pg.evaluate("window.__contrastAudit('.srcpop')") + pg.evaluate("window.__contrastAudit('nox-chat .msg.assistant:last-child')"); assert not v, '\n  '.join(v); assert not c, 'контраст цитат/карточки: ' + '; '.join(f"{x['sel']} «{x['txt']}» {x['cr']}<{x['need']}" for x in c[:6]); return 'axe + контраст AA'
            check(f'axe+контраст [{scheme}] цитаты [n] и hover-card источника', cite)
            def menu():
                pg.locator('nox-chat .msg.assistant .card-b p').first.click(button='right'); pg.wait_for_selector('.cm-menu'); time.sleep(.3); v = axe(pg, '.cm-menu'); c = pg.evaluate("window.__contrastAudit('.cm-menu')"); pg.keyboard.press('Escape'); assert not v, '\n  '.join(v); assert not c, 'контраст меню: ' + str(c[:3]); return 'axe + контраст AA'
            check(f'axe+контраст [{scheme}] контекстное меню сообщения', menu)
        if not a.real:
            def tplax():
                bad = []
                for sc, q in [('tpl_compare', 'Сравни PostgreSQL и SQLite'), ('tpl_data', 'Как ускорились отчёты?'), ('tpl_steps', 'Как перенести базу без простоя?'), ('tpl_explainer', 'Что такое блокировка строк?'), ('photo', 'Расскажи про аргонавта')]:
                    ask(pg, q, sc); sel = 'nox-chat .msg.assistant:last-of-type .card'; v = axe(pg, sel); c = pg.evaluate(f"window.__contrastAudit('{sel}')")
                    bad += [f'{sc}: {m}' for m in v] + [f"{sc}: контраст {x['sel']} «{x['txt']}» {x['cr']}<{x['need']}" for x in c[:4]]
                assert not bad, '\n  '.join(bad); return '5 шаблонов: axe + контраст AA'
            check(f'axe+контраст [{scheme}] шаблоны карточек (сравнение/данные/шаги/объяснение/сводка)', tplax)
        pg.context.close()

    # R4: текст пустого состояния ПОВЕРХ aurora. Аудит по предкам фон-«сестру» aurora не видит, поэтому мерим по пикселям: прячем передний план, снимаем фон,
    # берём худший пиксель под каждым текстовым узлом в 3 фазах дрейфа × 5 миров × 2 схемы и считаем контраст с цветом текста (с учётом opacity).
    AUR = """async ([b64, items]) => { const img = await createImageBitmap(await (await fetch('data:image/png;base64,' + b64)).blob()); const cv = document.createElement('canvas'); cv.width = img.width; cv.height = img.height; const cx = cv.getContext('2d', {willReadFrequently: true}); cx.drawImage(img, 0, 0);
      const lum = (r, g, b) => { const f = (v) => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }; return .2126 * f(r) + .7152 * f(g) + .0722 * f(b); }; const out = [];
      for (const it of items) { const x = Math.max(0, Math.floor(it.x)), y = Math.max(0, Math.floor(it.y)), w = Math.max(1, Math.min(img.width - x, Math.ceil(it.w))), h = Math.max(1, Math.min(img.height - y, Math.ceil(it.h))); const d = cx.getImageData(x, y, w, h).data; let worst = 99;
        for (let i = 0; i < d.length; i += 16) { const a = it.a; const r = it.c[0] * a + d[i] * (1 - a), g = it.c[1] * a + d[i + 1] * (1 - a), b = it.c[2] * a + d[i + 2] * (1 - a); const L1 = lum(r, g, b), L2 = lum(d[i], d[i + 1], d[i + 2]); const cr = (Math.max(L1, L2) + .05) / (Math.min(L1, L2) + .05); if (cr < worst) worst = cr; }
        out.push({ sel: it.sel, cr: Math.round(worst * 100) / 100, need: it.need }); } return out; }"""
    GRAB = """() => { const cv = document.createElement('canvas'); cv.width = cv.height = 1; const cx = cv.getContext('2d', {willReadFrequently: true}); const rgba = (c) => { cx.clearRect(0,0,1,1); cx.fillStyle = '#000'; cx.fillStyle = c; cx.fillRect(0,0,1,1); const d = cx.getImageData(0,0,1,1).data; return [d[0], d[1], d[2], d[3]/255]; }; const e = document.querySelector('nox-chat .empty'); const out = [];
      for (const sel of ['.hero-s', '.fine', '.sug button span']) { for (const el of e.querySelectorAll(sel)) { const r = el.getBoundingClientRect(); const cs = getComputedStyle(el); if (!r.width || cs.webkitBackgroundClip === 'text') continue; const c = rgba(cs.color); let op = 1; for (let n = el; n && n !== e.parentElement; n = n.parentElement) op *= parseFloat(getComputedStyle(n).opacity); const big = parseFloat(cs.fontSize) >= 24 || (parseFloat(cs.fontSize) >= 18.66 && +cs.fontWeight >= 700); out.push({ sel, x: r.x, y: r.y, w: r.width, h: r.height, c, a: c[3] * op, need: big ? 3 : 4.5 }); } } return out; }"""
    for scheme in ['dark', 'light']:
        def aurora_contrast(scheme=scheme):
            pg = newpage(scheme); bad = []; pg.add_style_tag(content='nox-chat .empty > :not(.aurora){visibility:hidden !important}')
            for w in ['helion', 'chronos', 'somnium', 'forge', 'synapse']:
                pg.evaluate(f"document.querySelector('#pvW [data-w={w}]').click()"); time.sleep(.5)
                items = pg.evaluate("() => { document.querySelectorAll('nox-chat .empty > :not(.aurora)').forEach(e => e.style.visibility = 'visible'); const r = (" + GRAB + ")(); document.querySelectorAll('nox-chat .empty > :not(.aurora)').forEach(e => e.style.visibility = ''); return r; }")
                for ph in (0, 9000, 21000):
                    pg.evaluate(f"document.getAnimations().forEach(a => {{ a.pause(); a.currentTime = {ph}; }})"); time.sleep(.15); b64 = __import__('base64').b64encode(pg.screenshot()).decode()
                    for x in pg.evaluate(AUR, [b64, items]):
                        if x['cr'] < x['need']: bad.append(f"{w}@{ph}: {x['sel']} {x['cr']}<{x['need']}")
            pg.context.close(); assert not bad, f'{len(bad)} нарушений AA под aurora; примеры:\n  ' + '\n  '.join(sorted(set(bad))[:int(os.environ.get('A11Y_N', 10))]); return '5 миров × 3 фазы дрейфа, худший пиксель под текстом ≥ AA'
        check(f'контраст WCAG AA [{scheme}] текст пустого состояния поверх aurora (худший пиксель, 5 миров × 3 фазы)', aurora_contrast)

    # клавиатура
    pg = newpage('dark')
    def kb_flow():
        pg.focus('body'); order = []
        for _ in range(60):
            pg.keyboard.press('Tab'); d = pg.evaluate("(() => { let e = document.activeElement; while (e && e.shadowRoot && e.shadowRoot.activeElement) e = e.shadowRoot.activeElement; return e ? (e.id || e.getAttribute('aria-label') || e.tagName) : ''; })()"); order.append(d)
            if d == 'inp': break
        assert 'inp' in order, 'Tab не доходит до композера за 60 шагов: ' + ' > '.join(order[-8:]); return f'композер за {order.index("inp") + 1} Tab'
    check('клавиатура: Tab доходит до композера', kb_flow)
    def skip():
        pg.reload(); pg.wait_for_selector('nox-chat .feed'); time.sleep(.5); pg.focus('body'); pg.keyboard.press('Tab'); first = pg.evaluate("(() => { let e = document.activeElement; return e.id || e.tagName; })()")
        n = 1
        while first != 'skipIn' and n < 30: pg.keyboard.press('Tab'); first = pg.evaluate("(() => { let e = document.activeElement; return e.id || e.tagName; })()"); n += 1
        assert first == 'skipIn' and n <= 25, 'нет skip-ссылки «К вводу» в начале порядка Tab'; pg.keyboard.press('Enter'); time.sleep(.2); assert pg.evaluate("document.activeElement.id") == 'inp', 'skip-ссылка не ставит фокус в композер'; return f'skip-ссылка на {n}-м Tab → композер'
    check('клавиатура: skip-ссылка «К вводу сообщения» → композер', skip)
    def kb_send():
        pg.focus('nox-chat #inp'); pg.keyboard.type('Привет'); pg.keyboard.press('Enter'); pg.wait_for_function("document.querySelectorAll('nox-chat .msg.user').length>=1", timeout=5000); pg.wait_for_function("!document.querySelector('nox-chat').busy", timeout=240000); time.sleep(.6)
    check('клавиатура: Enter отправляет', kb_send)
    def kb_panel():
        if a.real: return 'real: пропущено'
        pg.select_option('#pvSc', 'long'); ask(pg, 'Сравни PostgreSQL и SQLite в таблице и покажи пример запроса')
        b = pg.locator('nox-chat .msg.assistant .cb[data-type="table"] .cb-open').first; b.scroll_into_view_if_needed(); b.focus(); time.sleep(.4); fv = pg.evaluate("(() => { const s = getComputedStyle(document.activeElement); return [s.outlineStyle, s.outlineWidth, s.opacity]; })()")
        assert fv[0] != 'none' and fv[1] != '0px', f'нет видимого кольца фокуса на кнопке «открыть»: {fv}'; assert float(fv[2]) >= .99, f'кнопка «открыть» невидима при фокусе: {fv}'
        pg.keyboard.press('Enter'); pg.wait_for_selector('nox-chat .art:not([hidden])', timeout=4000); time.sleep(.5)
        inside = pg.evaluate("!!document.activeElement.closest('.art')"); assert inside, 'фокус не перешёл в панель артефактов'
        pg.keyboard.press('Escape'); pg.wait_for_selector('nox-chat .art', state='hidden', timeout=3000); time.sleep(.2)
        back = pg.evaluate("document.activeElement.classList.contains('cb-open') || !!document.activeElement.closest('.cb')"); assert back, 'после Esc фокус не вернулся к кнопке-источнику'; return 'открыть Enter → фокус в панели → Esc → фокус назад'
    check('клавиатура: панель артефактов (фокус внутрь, Esc, возврат фокуса)', kb_panel)
    def tabs_arrows():
        if a.real: return 'real: пропущено'
        pg.locator('nox-chat .msg.assistant .cb[data-type="table"] .cb-open').first.click(force=True); pg.wait_for_selector('nox-chat .art:not([hidden])'); pg.locator('nox-chat .art-seg [data-tab="view"]').focus(); pg.keyboard.press('ArrowRight'); time.sleep(.2)
        sel = pg.evaluate("document.querySelector('nox-chat .art-seg [aria-selected=true]').dataset.tab"); pg.keyboard.press('Escape'); assert sel == 'src', f'стрелки в tablist не переключают вкладки ({sel})'
    check('клавиатура: tablist панели — стрелки ←/→ переключают вкладки', tabs_arrows)
    def live_ok():
        v = pg.evaluate("(() => { const f = document.querySelector('nox-chat #feed'); return [f.getAttribute('aria-live'), f.getAttribute('role')]; })()"); return str(v)
    check('лента: aria-live не «polite» на всём потоке (иначе скринридер читает каждый кадр)', lambda: (lambda v: v[0] in (None, 'off') or (_ for _ in ()).throw(Exception(f'feed aria-live={v}')))(pg.evaluate("(() => { const f = document.querySelector('nox-chat #feed'); return [f.getAttribute('aria-live')]; })()")))
    check('есть отдельный status-регион для объявления «ответ готов»', lambda: pg.locator('nox-chat #srStatus[role="status"]').count() == 1 or (_ for _ in ()).throw(Exception('нет #srStatus')))
    pg.context.close()

    # reduced motion
    def reduced():
        r = newpage('dark', reduced='reduce'); ask(r, 'Привет, как дела?', 'long')
        inf = r.evaluate("document.getAnimations().filter(a => { const t = a.effect && a.effect.getComputedTiming(); return t && t.iterations === Infinity && a.playState === 'running'; }).map(a => (a.animationName || a.transitionProperty || '?') + '@' + ((a.effect.target && (a.effect.target.className || a.effect.target.tagName)) || '')).slice(0, 8)")
        r.context.close(); assert not inf, 'бесконечные анимации при prefers-reduced-motion: ' + '; '.join(map(str, inf)); return 'нет бесконечных анимаций'
    check('prefers-reduced-motion: нет бесконечных анимаций (орб, скелетон, каретка, пульс)', reduced)
    br.close()
bad = [r for r in res if not r[1]]; print(f"\n{len(res) - len(bad)}/{len(res)} a11y-проверок прошло" + (' — ЕСТЬ FAIL' if bad else '')); sys.exit(1 if bad else 0)
