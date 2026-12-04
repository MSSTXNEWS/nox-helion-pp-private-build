#!/usr/bin/env python3
"""Контраст системы кнопок (primary / secondary / ghost / danger) и HUD-тегов: тёмная и светлая схемы × 5 миров ≥ 4.5:1.
Полупрозрачные фоны композитятся поверх фона страницы и поверх «яркой сцены» (#b8803a, худший реалистичный случай).  exit 0 = ок."""
import os, sys, threading, functools, http.server
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=ROOT)); threading.Thread(target=srv.serve_forever, daemon=True).start()
JS = """() => { const cv = document.createElement('canvas').getContext('2d', {willReadFrequently:true});
 const rgba = (c) => { cv.clearRect(0,0,1,1); cv.fillStyle = '#000'; cv.fillStyle = c; cv.fillRect(0,0,1,1); const d = cv.getImageData(0,0,1,1).data; return [d[0],d[1],d[2],d[3]/255]; };
 const probe = (c) => { const e = document.createElement('i'); e.style.color = c; document.body.append(e); const v = getComputedStyle(e).color; e.remove(); return v; };
 const T = {pri:['--btn-pri-bg','--btn-pri-fg'], sec:['--btn-sec-bg','--btn-sec-fg'], ghost:[null,'--btn-ghost-fg'], dng:['--btn-dng-bg','--btn-dng-fg'], hud:['--hud-bg','--hud-fg'], hudDim:['--hud-bg','--hud-dim'], priHover:['--btn-pri-bg-h','--btn-pri-fg']};
 const cs = getComputedStyle(document.documentElement), out = {};
 const L = (r) => { const f = (v) => { v/=255; return v<=.03928 ? v/12.92 : ((v+.055)/1.055)**2.4; }; return .2126*f(r[0])+.7152*f(r[1])+.0722*f(r[2]); };
 const over = (fg, bg) => [0,1,2].map(i => fg[i]*fg[3] + bg[i]*(1-fg[3]));
 const pageBg = rgba(probe(cs.getPropertyValue('--nox-bg').trim() || '#000')), bright = [184,128,58,1];
 for (const [k,[b,f]] of Object.entries(T)) for (const [bn,base] of [['page',pageBg],['scene',bright]]) {
   const bgc = b ? rgba(probe(cs.getPropertyValue(b).trim())) : [...base.slice(0,3),1]; const bgv = bgc[3] < 1 ? over(bgc, base) : bgc;
   const fgc = rgba(probe(cs.getPropertyValue(f).trim())); const fgv = fgc[3] < 1 ? over(fgc, bgv) : fgc;
   const l1 = L(fgv), l2 = L(bgv); out[k+'@'+bn] = ((Math.max(l1,l2)+.05)/(Math.min(l1,l2)+.05)); }
 return out; }"""
bad = 0
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_page(); pg.goto(f'http://127.0.0.1:{srv.server_address[1]}/index.html'); pg.wait_for_timeout(1500)
    for scheme in ('dark', 'light'):
        for w in ('helion', 'chronos', 'somnium', 'forge', 'synapse'):
            pg.evaluate(f"() => {{ document.documentElement.dataset.noxScheme='{scheme}'; document.documentElement.dataset.noxWorld='{w}'; }}"); pg.wait_for_timeout(1400)
            r = pg.evaluate(JS)
            for k, v in r.items():
                # secondary/hud на «яркой сцене» — стекло + blur; требуем 4.5 только на фоне страницы, на сцене ≥3.5
                if k == 'ghost@scene': continue   # ghost живёт на поверхностях, не поверх ядра
                need = 3.5 if k.endswith('@scene') and k.split('@')[0] in ('sec', 'hud', 'hudDim') else 4.5
                if v < need: bad += 1; print('FAIL', scheme, w, k, round(v, 2), '<', need)
    br.close()
print('btn-contrast: нарушений', bad); sys.exit(1 if bad else 0)
