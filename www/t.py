from playwright.sync_api import sync_playwright
import os
from PIL import Image
with sync_playwright() as p:
    b=p.chromium.launch(channel='chrome')
    g=b.new_page(viewport={'width':1440,'height':860}); err=[]
    g.on('pageerror',lambda e:err.append(str(e))); g.goto('file://'+os.getcwd()+'/index.html'); g.wait_for_timeout(2000)
    g.screenshot(path='d1.png')
    st=lambda:g.evaluate("['header','footer','nav'].map(s=>document.querySelector(s).classList.contains('open'))")
    print(st())
    g.mouse.move(720,4); g.wait_for_timeout(500); print('top',st()); g.screenshot(path='d2.png')
    g.mouse.move(720,857); g.wait_for_timeout(700); print('bot',st()); g.screenshot(path='d3.png')
    g.mouse.move(4,430); g.wait_for_timeout(700); print('left',st()); g.screenshot(path='d4.png')
    g.mouse.move(800,430); g.wait_for_timeout(900); print('away',st())
    g.evaluate("document.querySelector('#services').scrollIntoView()"); g.wait_for_timeout(1500); g.screenshot(path='d5.png')
    g.evaluate("document.querySelector('#reso').scrollIntoView()"); g.wait_for_timeout(1500); g.screenshot(path='d6.png')
    print(err,len(g.query_selector_all('.col')),g.evaluate("[...document.querySelectorAll('[href^=\"#\"]')].map(a=>a.getAttribute('href').slice(1)).filter(t=>!document.getElementById(t)&&!document.getElementById('c-'+t))"))
    b.close()
c=Image.new('RGB',(2896,2612),(90,90,90))
for i,n in enumerate([1,2,3,4,5,6]): c.paste(Image.open(f'd{n}.png'),((i%2)*1456,(i//2)*876))
c.resize((1448,1306)).save('dd.png')
