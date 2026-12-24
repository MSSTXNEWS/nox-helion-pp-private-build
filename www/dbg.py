from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(channel='chrome');g=b.new_page(viewport={'width':1440,'height':860})
    g.on('response',lambda r:print(r.status,r.url) if r.status>=400 else None)
    g.goto('http://localhost:8765/index.html');g.wait_for_timeout(1500)
    print(g.evaluate("[document.elementFromPoint(3,430).className,[...document.querySelectorAll('.me')].map(e=>e.className+' '+JSON.stringify(e.getBoundingClientRect()))]"))
    g.mouse.move(3,430);g.wait_for_timeout(900)
    print(g.evaluate("[document.body.className,getComputedStyle(document.querySelector('#ml')).transform,getComputedStyle(document.querySelector('#ml')).visibility]"))
    b.close()
