from playwright.sync_api import sync_playwright
from PIL import Image
with sync_playwright() as p:
    b=p.chromium.launch(channel='chrome')
    for n,w,h in [('web',1440,860),('phone',390,844),('flip',360,780),('laptop',1366,640)]:
        g=b.new_page(viewport={'width':w,'height':h}); err=[]
        g.on('pageerror',lambda e:err.append(str(e))); g.goto('http://localhost:8765/index.html'); g.wait_for_timeout(1500)
        if w>900: g.mouse.move(3,h//2)
        else: g.mouse.click(5,h//2)
        g.wait_for_timeout(900); g.screenshot(path=f'{n}_menus.png')
        r=g.evaluate("""[...document.querySelectorAll('.mm')].map(m=>({open:getComputedStyle(m).visibility,over:m.scrollHeight-m.clientHeight,low:Math.min(...[...m.querySelectorAll('.mb')].map(a=>a.getBoundingClientRect().height))|0,bottom:Math.max(...[...m.children].map(a=>a.getBoundingClientRect().bottom))|0}))""")
        g.click('#mr a[href="#c-memory"]'); g.wait_for_timeout(900)
        print(n,err,r,'closed',not g.evaluate("document.body.classList.contains('menus')"))
    b.close()
