from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(channel='chrome')
    for name,w,h,touch in [('web',1440,860,False),('phone',390,844,True),('flip',360,780,True)]:
        g=b.new_page(viewport={'width':w,'height':h},has_touch=touch,is_mobile=touch);err=[]
        g.on('pageerror',lambda e:err.append(str(e)))
        g.goto('http://localhost:8765/index.html');g.wait_for_timeout(1500)
        g.screenshot(path=f'/tmp/{name}_top.png')
        r=g.evaluate("()=>{const s=document.querySelector('#trust .st2').getBoundingClientRect();const f=document.querySelector('footer').getBoundingClientRect();return{stop:[s.width,s.height,s.x+s.width<=innerWidth],footerTop:Math.round(f.top),ov:document.documentElement.scrollWidth-innerWidth,moving:document.querySelectorAll('.tl:not(.off)').length,all:document.querySelectorAll('.tl').length}}")
        g.click('#trust .q');g.keyboard.type('бизнес');r['hits']=g.locator('#pal li').all_inner_texts()[:2];g.keyboard.press('Enter');g.wait_for_timeout(500)
        r['sheet']=g.evaluate("()=>!document.querySelector('#sheet').hidden");g.screenshot(path=f'/tmp/{name}_sheet.png');g.keyboard.press('Escape')
        g.keyboard.press('Control+k');r['ctrlk']=g.evaluate("()=>!document.querySelector('#pal').hidden");g.keyboard.press('Escape')
        g.evaluate("()=>document.querySelector('#chips [data-c=rolesx]').click()");g.wait_for_timeout(1500);r['chip']=g.evaluate("()=>{const c=document.querySelector('#chips').getBoundingClientRect(),s=document.querySelector('#rolesx').getBoundingClientRect(),m=document.querySelector('#main').getBoundingClientRect(),h=document.querySelector('#home').parentElement;return{chips:[c.top,c.height],roles:s.top,main:[m.top,m.height],parent:h.className}}")
        g.wait_for_timeout(1200);g.screenshot(path=f'/tmp/{name}_roles.png')
        g.click('#trust .st2');g.wait_for_timeout(700);r['stoplog']=g.evaluate("()=>document.querySelector('#log').lastElementChild?.textContent")
        g.evaluate("()=>document.body.classList.add('menus')");g.wait_for_timeout(700)
        r['menuMin']=g.evaluate("()=>Math.min(...[...document.querySelectorAll('.mb')].map(x=>x.getBoundingClientRect().height))")
        g.screenshot(path=f'/tmp/{name}_menus.png')
        print(name,r,err)
        g.close()
    b.close()
