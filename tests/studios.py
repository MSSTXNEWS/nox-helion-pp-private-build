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
        await pg.click('[data-a="plan"]'); await pg.wait_for_function("document.querySelector('#wrSug')?.innerText.includes('НОКС недоступен')", timeout=15000)
        ck('writer: без НОКС честный статус, текст не изменён', 'НОКС недоступен' in await pg.inner_text('#wrSug') and 'Первое' in await pg.inner_text('.ProseMirror'), (await pg.inner_text('#wrSug'))[:200] + ' | ' + (await pg.inner_text('.ProseMirror'))[:100])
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
        # --- студийный чат: гард корпуса юриста, честный offline, контракт карточек
        reqs = []; pg.on('request', lambda r: reqs.append(r.url) if '/api/turn' in r.url else None)
        await go(pg, 'legal'); await pg.fill('#lgPaste', 'Статья 222. Самовольная постройка\n\nСамовольной постройкой является здание, возведённое на земельном участке без разрешения.'); await pg.fill('#lgPN', 'Кодекс'); await pg.click('#lgPA'); await pg.wait_for_timeout(400)
        await pg.fill('.st-chat textarea', 'банкротство физических лиц и алименты'); await pg.click('.st-chat button[type=submit]'); await pg.wait_for_timeout(800)
        ck('legal-чат: нет совпадений -> «Не найдено», модель НЕ вызвана', 'Не найдено' in await pg.inner_text('.st-log') and not reqs, reqs)
        await pg.fill('.st-chat textarea', 'самовольной постройкой что это'); await pg.click('.st-chat button[type=submit]'); await pg.wait_for_timeout(2500)
        ck('legal-чат: с совпадением модель вызвана; без НОКС честно, ничего не придумано', bool(reqs) and 'НОКС недоступен' in await pg.inner_text('.st-log') and await pg.locator('.st-chat [data-save]').count() == 0)
        await pg.fill('#lgQ', 'ст. 222'); await pg.press('#lgQ', 'Enter'); await pg.wait_for_timeout(300); await pg.click('#lgRes [data-c="0"]'); await pg.wait_for_timeout(500)
        ck('legal-чат: карточка нормы создаётся из корпуса (с источником)', 'Норма' in await pg.inner_text('.st-cards') and 'одекс, абз.' in await pg.inner_text('.st-cards'), (await pg.inner_text('.st-cards'))[:200])
        await pg.click('.st-cards [data-open]'); await pg.wait_for_timeout(300); ck('legal-чат: норма применяется как выписка в документ', await pg.locator('#lgQuotes li:not(.st-note)').count() == 1)
        await go(pg, 'writer'); inv = await pg.evaluate("""async()=>{const r=await import('/src/studios/registry.js');const d=r.DEFS.writer;const ok={id:'1',type:'idea',title:'Идея',payload:{text:'x'},refs:[],status:'draft',version:1};return [r.validateCard(d,ok).length,r.validateCard(d,{...ok,payload:{text:' '}}).join(';'),r.validateCard(d,{...ok,type:'zzz'}).join(';'),r.validateCard(d,{...ok,version:0}).join(';')]}""")
        rg = await pg.evaluate("""async()=>{const r=await import('/src/studios/registry.js');const bad=structuredClone(r.DEFS);delete bad.writer.stages;bad.legal.cards[0].fields[0].kind='zzz';return [r.REGISTRY_ERRORS.length,r.validateRegistry(bad).join(' | '),typeof r.cardSchema,Object.keys(r.DEFS).length]}""")
        ck('Ajv: реестр из 7 студий валиден; неверный отклоняется с указанием поля', rg[0] == 0 and rg[3] == 7 and 'stages' in rg[1] and 'legal.cards.0.fields.0.kind' in rg[1], rg)
        ck('карточки: валидатор принимает верную и называет поле у неверных', inv[0] == 0 and 'payload.text' in inv[1] and 'type' in inv[2] and 'version' in inv[3], inv)
        await pg.evaluate("document.dispatchEvent(new CustomEvent('studio-chat-addcard',{detail:{studio:'writer',type:'idea',title:'Идея',payload:{text:'Идея про осень'},refs:[]}}))"); await pg.wait_for_timeout(400)
        await pg.click('.st-cards [data-open]'); await pg.wait_for_timeout(400); ck('writer-чат: карточка применяется в документ', 'Идея про осень' in await pg.inner_text('.ProseMirror'))
        await pg.evaluate("document.dispatchEvent(new CustomEvent('studio-chat-addcard',{detail:{studio:'writer',type:'idea',title:'Идея',payload:{text:''},refs:[]}}))"); await pg.wait_for_timeout(300); ck('writer-чат: невалидная карточка не создаётся', await pg.locator('.st-cards > li:not(.st-note)').count() == 1)
        # --- видео: WebCodecs + честность
        await go(pg, 'video'); ck('video: студия и честный статус', await pg.locator('#vdFile').count() == 1)
        # --- чистые функции
        r = await pg.evaluate("""async()=>{const l=await import('/src/studios/legal.js'),t=await import('/src/studios/translator.js'),w=await import('/src/studios/writer.js');return [l.artRef('см. ст. 222.1 ГК'),l.stem('самовольной'),t.scriptOf('Привет мир'),t.scriptOf('Hello world'),w.textStats('Раз два три. Четыре пять.').sents]}""")
        ck('чистые функции', r == ['222.1', 'самов', 'cyrillic', 'latin', 2], r)
        await b.close()
    print(f'{sum(R)}/{len(R)}'); sys.exit(0 if all(R) else 1)
asyncio.run(main())
