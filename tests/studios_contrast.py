import asyncio, mimetypes, os, sys
from playwright.async_api import async_playwright
ROOT='/home/claude/studios-wt'; CA=open(ROOT+'/tests/contrast-audit.js',encoding='utf-8').read()
async def serve(route):
    u=route.request.url.split('://nox.local/')[1].split('?')[0].split('#')[0] or 'index.html'; fp=os.path.join(ROOT,u)
    if os.path.isfile(fp):
        ct=mimetypes.guess_type(fp)[0] or 'application/octet-stream'
        if fp.endswith(('.js','.mjs')): ct='text/javascript'
        await route.fulfill(body=open(fp,'rb').read(), content_type=ct)
    else: await route.fulfill(status=404, body='nf')
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        for scheme in ['dark','light']:
            ctx=await b.new_context(viewport={'width':1280,'height':900},color_scheme=scheme); await ctx.add_init_script(f"localStorage.setItem('nox.scheme','{scheme}')")
            pg=await ctx.new_page(); await pg.route('http://nox.local/**',serve)
            for i in ['writer','designer','legal','photo','video','music','translator']:
                await pg.goto('http://nox.local/index.html#/studio-'+i); await pg.wait_for_selector('#sxp .st-body > *'); await pg.wait_for_timeout(800); await pg.add_script_tag(content=CA)
                r=await pg.evaluate("window.__contrastAudit('#sxp')"); print(scheme,i,len(r),[str(x)[:150] for x in r[:3]])
            await ctx.close()
        await b.close()
asyncio.run(main())
