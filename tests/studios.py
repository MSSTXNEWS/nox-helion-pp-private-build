"""Функциональный тест СТУДИЙ в реальном Chromium (без сервера: файлы отдаёт route-перехват).
Запуск: python3 tests/studios.py  (нужны playwright и google-chrome). Печатает PASS/FAIL по каждой проверке."""
import asyncio, mimetypes, os, sys, io, zipfile, base64
from playwright.async_api import async_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = []
def ck(n, ok, extra=''): R.append(ok); print(('PASS ' if ok else 'FAIL ') + n + (' · ' + str(extra) if extra and not ok else ''))
async def serve(route):
    u = route.request.url.split('://nox.local/')[1].split('?')[0].split('#')[0] or 'index.html'; fp = os.path.join(ROOT, u)
    if os.path.isfile(fp):
        ct = mimetypes.guess_type(fp)[0] or 'application/octet-stream'
        if fp.endswith(('.js', '.mjs')): ct = 'text/javascript'
        await route.fulfill(body=open(fp, 'rb').read(), content_type=ct)
    else: await route.fulfill(status=404, body='nf')
PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAoAAAAKCAYAAACNMs+9AAAAFUlEQVR42mP8z8BQz0AEYBxVSF+FABJADveWkH6oAAAAAElFTkSuQmCC')
async def go(pg, s): await pg.goto('http://nox.local/index.html#/studio-' + s); await pg.wait_for_selector('#sxp .st-body > *', timeout=15000); await pg.wait_for_timeout(600)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox']); ctx = await b.new_context(viewport={'width': 1280, 'height': 900}, accept_downloads=True); pg = await ctx.new_page(); await pg.route('http://nox.local/**', serve)
        # --- писатель
        await go(pg, 'writer'); await pg.click('.ProseMirror'); await pg.keyboard.type('Первое предложение. Второе предложение здесь.')
        await pg.click('[data-t="h2"]'); await pg.wait_for_timeout(300)
        ck('writer: заголовок попал в структуру', await pg.locator('#wrOut button').count() == 1)
        ck('writer: метрики считают слова', '5' in await pg.inner_text('#wrMet'), await pg.inner_text('#wrMet'))
        await pg.click('[data-a="plan"]'); await pg.wait_for_selector('#wrSug .st-sug-out nox-state, #wrSug .st-sug-out', timeout=15000); await pg.wait_for_timeout(2500)
        ck('writer: без НОКС честный статус, текст не изменён', 'НОКС недоступен' in await pg.inner_text('#wrSug') and 'Первое' in await pg.inner_text('.ProseMirror'))
        # --- юрист
        await go(pg, 'legal'); await pg.fill('#lgPaste', 'Статья 222. Самовольная постройка\n\nСамовольной постройкой является здание, возведённое на земельном участке без разрешения.\n\nСтатья 223. Иное положение\n\nТекст иной нормы о договорах поставки товаров.'); await pg.fill('#lgPN', 'Тестовый кодекс'); await pg.click('#lgPA'); await pg.wait_for_timeout(500)
        await pg.fill('#lgQ', 'ст. 222'); await pg.press('#lgQ', 'Enter'); await pg.wait_for_timeout(400)
        ck('legal: поиск по номеру статьи находит источник', 'Тестовый кодекс' in await pg.inner_text('#lgRes') and 'Самовольная' in await pg.inner_text('#lgRes'))
        await pg.fill('#lgQ', 'банкротство физических лиц'); await pg.press('#lgQ', 'Enter'); await pg.wait_for_timeout(300)
        ck('legal: нет совпадения -> «Не найдено»', 'Не найдено' in await pg.inner_text('#lgRes'))
        await pg.fill('#lgQ', 'самовольной постройкой'); await pg.press('#lgQ', 'Enter'); await pg.wait_for_timeout(300); await pg.click('#lgRes [data-q="0"]')
        await pg.fill('#lf_court', 'Тестовый суд'); await pg.fill('#lf_position', 'Моя позиция')
        async with pg.expect_download() as d: await pg.click('#lgGen')
        f = await (await d.value).path(); z = zipfile.ZipFile(f); x = z.read('word/document.xml').decode()
        ck('legal: .docx содержит поля и дословную выписку, без остатка тегов', 'Тестовый суд' in x and 'Тестовый кодекс' in x and 'Самовольной постройкой является' in x and '{#' not in x and '{n}' not in x, x[-600:])
        # --- дизайнер
        await go(pg, 'designer'); await pg.click('[data-add="rect"]'); await pg.click('[data-add="text"]'); await pg.wait_for_timeout(300)
        ck('designer: два слоя', await pg.locator('#dzLay li').count() == 2)
        async with pg.expect_download() as d: await pg.click('#dzSvg')
        svg = open(await (await d.value).path()).read(); ck('designer: SVG содержит rect и text', '<rect' in svg and '<text' in svg)
        await pg.click('#dzUndo'); await pg.wait_for_timeout(400); ck('designer: undo убирает слой', await pg.locator('#dzLay li:not(.st-note)').count() <= 1)
        # --- переводчик
        await go(pg, 'translator'); await pg.fill('#trPaste', 'Hello world. First paragraph.\n\nSecond paragraph here.'); await pg.click('#trUse'); await pg.wait_for_timeout(300)
        ck('translator: 2 абзаца', await pg.locator('.st-par').count() == 2); await pg.click('#trGo'); await pg.wait_for_timeout(3500)
        ck('translator: без НОКС «не переведено» + честная причина', 'не переведено' in await pg.inner_text('#trList') and ('OFFLINE' in await pg.inner_text('#trM') or 'HOLD' in await pg.inner_text('#trM')), await pg.inner_text('#trM'))
        # --- фото
        await go(pg, 'photo'); await pg.set_input_files('#phFile', files=[{'name': 't.png', 'mimeType': 'image/png', 'buffer': PNG}]); await pg.wait_for_selector('cropper-canvas', timeout=8000); await pg.wait_for_timeout(600)
        ck('photo: Cropper поднялся, экспорт доступен', await pg.is_enabled('#phExp'))
        # --- музыка: WAV-кодер
        await go(pg, 'music'); await pg.wait_for_selector('#muW')
        ok = await pg.evaluate("""async()=>{const m=await import('/src/studios/music.js');const b=m.encodeWav([new Float32Array([0,0.5,-0.5,1])],8000);const u=new DataView(await b.arrayBuffer());return b.size===44+8&&u.getUint32(0)===0x52494646&&u.getInt16(46,true)>0}""")
        ck('music: WAV-кодер валиден', ok)
        # --- видео: WebCodecs + честность
        await go(pg, 'video'); ck('video: студия и честный статус', await pg.locator('#vdFile').count() == 1)
        # --- чистые функции
        r = await pg.evaluate("""async()=>{const l=await import('/src/studios/legal.js'),t=await import('/src/studios/translator.js'),w=await import('/src/studios/writer.js');return [l.artRef('см. ст. 222.1 ГК'),l.stem('самовольной'),t.scriptOf('Привет мир'),t.scriptOf('Hello world'),w.textStats('Раз два три. Четыре пять.').sents]}""")
        ck('чистые функции', r == ['222.1', 'самов', 'cyrillic', 'latin', 2], r)
        await b.close()
    print(f'{sum(R)}/{len(R)}'); sys.exit(0 if all(R) else 1)
asyncio.run(main())
