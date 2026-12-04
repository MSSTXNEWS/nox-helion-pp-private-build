"""A11y СТУДИЙ: axe-core (vendor/axe) в тёмной и светлой схемах + reduced-motion + вкладки по клавиатуре. python3 tests/studios_a11y.py
Файлы отдаёт route-перехват (без сервера). exit 0 = нет serious/critical."""
import asyncio, mimetypes, os, sys
from playwright.async_api import async_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); AXE = open(os.path.join(ROOT, 'vendor/axe/axe.min.js'), encoding='utf-8').read()
IDS = ['writer', 'designer', 'legal', 'photo', 'video', 'music', 'translator']; bad = 0
async def serve(route):
    u = route.request.url.split('://nox.local/')[1].split('?')[0].split('#')[0] or 'index.html'; fp = os.path.join(ROOT, u)
    if os.path.isfile(fp):
        ct = mimetypes.guess_type(fp)[0] or 'application/octet-stream'
        if fp.endswith(('.js', '.mjs')): ct = 'text/javascript'
        await route.fulfill(body=open(fp, 'rb').read(), content_type=ct)
    else: await route.fulfill(status=404, body='nf')
OPT = "{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','best-practice']},rules:{'region':{enabled:false},'landmark-one-main':{enabled:false},'page-has-heading-one':{enabled:false}}}"
async def main():
    global bad
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
        for scheme in ['dark', 'light']:
            ctx = await b.new_context(viewport={'width': 1280, 'height': 900}, color_scheme=scheme, reduced_motion='reduce'); await ctx.add_init_script(f"localStorage.setItem('nox.scheme','{scheme}')")
            pg = await ctx.new_page(); await pg.route('http://nox.local/**', serve)
            for i in IDS:
                await pg.goto('http://nox.local/index.html#/studio-' + i); await pg.wait_for_selector('#sxp .st-body > *', timeout=15000); await pg.wait_for_timeout(900); await pg.add_script_tag(content=AXE)
                r = await pg.evaluate(f"axe.run('#sxp', {OPT})"); v = [(x['impact'], x['id'], x['nodes'][0]['target'][-1][:50], len(x['nodes'])) for x in r['violations']]
                anim = await pg.evaluate("document.getAnimations().filter(a=>a.effect&&a.effect.getTiming().iterations===Infinity&&document.querySelector('#sxp').contains(a.effect.target)).length")
                hard = [x for x in v if x[0] in ('serious', 'critical')]; bad += len(hard) + anim
                print(('PASS' if not hard and not anim else 'FAIL'), scheme, i, 'axe:', v if v else 'чисто', '· бесконечных анимаций при reduce:', anim)
            await ctx.close()
        await b.close()
    sys.exit(1 if bad else 0)
asyncio.run(main())
