from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(channel='chrome')
    for n,w,h in [('web',1440,860),('phone',390,844)]:
        g=b.new_page(viewport={'width':w,'height':h}); err=[]
        g.on('pageerror',lambda e:err.append(str(e))); g.goto('http://localhost:8765/index.html'); g.wait_for_timeout(1500)
        shot=lambda k,t=1200:(g.wait_for_timeout(t),g.screenshot(path=f'{n}_{k}.png'))
        for k in ['mainx','reso','studios','rolesx','widgets','reports']:
            g.evaluate(f"go('{k}')"); shot(k)
        g.evaluate("go('dash')"); shot('dash',2500)
        g.evaluate("go('home')"); 
        for c in ['добавь задачу проверить сервер','скрой миры','крупнее','добавь виджет календарь','отчет','скрой музыка','студии наверх','мир forge','абракадабра','открой Писатель']:
            g.evaluate("""c=>{const i=document.querySelector('#cmd input');i.value=c;i.form.requestSubmit()}""",c); g.wait_for_timeout(150)
        shot('sheet')
        print(n,err,g.evaluate("""({cols:[...document.querySelectorAll('#reso .col')].map(c=>[Math.round(c.getBoundingClientRect().x),Math.round(c.getBoundingClientRect().width)]),tiles:document.querySelectorAll('.tl:not([aria-hidden])').length,worlds:document.querySelector('#worlds').classList.contains('gone'),tasks:localStorage.getItem('nox.tasks'),over:document.querySelector('#main').scrollWidth-innerWidth})"""))
        a=g.evaluate("document.querySelector('.run').scrollLeft");g.keyboard.press('Escape');g.evaluate("go('studios')");g.wait_for_timeout(1500);print('run',a,g.evaluate("document.querySelector('.run').scrollLeft"))
    b.close()
