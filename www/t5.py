from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(channel='chrome')
    for name,w,h,m in [('web',1120,1150,False),('phone',390,844,True)]:
        g=b.new_page(viewport={'width':w,'height':h},has_touch=m,is_mobile=m);err=[]
        g.on('pageerror',lambda e:err.append(str(e)))
        g.goto('http://localhost:8765/index.html');g.wait_for_timeout(1500)
        r={'theme':g.evaluate('()=>document.body.dataset.theme'),'foot':g.evaluate("()=>[...document.querySelectorAll('#foot .f')].filter(f=>f.offsetWidth).map(f=>f.title)")}
        g.screenshot(path=f'/tmp/{name}_l.png')
        g.evaluate("()=>document.body.classList.add('menus')");g.wait_for_timeout(1200)
        r['live']=g.evaluate("()=>[...document.querySelectorAll('.mm .mb b')].filter(x=>x.style.backgroundImage.includes('webp')).length")
        g.screenshot(path=f'/tmp/{name}_lm.png')
        a=g.screenshot();g.wait_for_timeout(900);r['moving']=a!=g.screenshot()
        for t in ['synapse','somnium','forge','chronos','helion']:
            g.evaluate(f"()=>document.querySelector('#mr [data-theme-b={t}]').click()");g.wait_for_timeout(900);g.screenshot(path=f'/tmp/{name}_{t}.png')
        g.reload();g.wait_for_timeout(1000);r['saved']=g.evaluate('()=>document.body.dataset.theme')
        print(name,r,err);g.close()
    b.close()
