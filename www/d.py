from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    g=p.chromium.launch(channel='chrome').new_page(viewport={'width':1120,'height':1150});g.goto('http://localhost:8765/index.html');g.wait_for_timeout(1500)
    print(g.evaluate("()=>{const o=[];for(let y=700;y<900;y+=8){const e=document.elementFromPoint(3,y);if(e)o.push(e.tagName+'#'+e.id+'.'+e.className+' '+e.textContent.slice(0,30))}return [...new Set(o)]}"))
    print(g.evaluate("()=>[...document.querySelectorAll('#foot .f')].map(f=>[f.title,f.dataset.t,f.getAttribute('href')])"))
    g.evaluate("()=>document.querySelector('#chips [data-c=rolesx]').click()");g.wait_for_timeout(1800);g.screenshot(path='/tmp/c.png')
    g.set_viewport_size({'width':390,'height':844});g.reload();g.wait_for_timeout(1500)
    print(g.evaluate("()=>({foot:[...document.querySelectorAll('#foot .f')].filter(f=>f.offsetWidth).map(f=>f.title),ov:document.documentElement.scrollWidth-innerWidth,toasts:document.querySelector('#toasts').textContent})"))
    g.screenshot(path='/tmp/p6.png');g.click('#foot [title=Дашборды]');g.wait_for_timeout(1500);g.screenshot(path='/tmp/pd.png')
