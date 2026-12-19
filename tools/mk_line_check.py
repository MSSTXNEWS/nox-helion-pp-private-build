#!/usr/bin/env python3
"""Проверка --mk-line >= 3:1 (WCAG 1.4.11): color-mix(srgb, text 45%, bg) против bg/surface/surface-2 для 5 миров, ночь и день, 6 оттенков.
Запуск из корня репо: python3 -I tools/mk_line_check.py ; rc=1 при провале. Читает src/tokens.css и src/scheme-day.css."""
import re, math, sys
tk = open('src/tokens.css', encoding='utf-8').read()
def ok2lin(c): return c/12.92 if c <= .0031308 else None
def oklch(L, C, h):
    a = C*math.cos(math.radians(h)); b = C*math.sin(math.radians(h))
    l_ = (L+.3963377774*a+.2158037573*b)**3; m_ = (L-.1055613458*a-.0638541728*b)**3; s_ = (L-.0894841775*a-1.2914855480*b)**3
    r = 4.0767416621*l_-3.3077115913*m_+.2309699292*s_
    g = -1.2684380046*l_+2.6097574011*m_-.3413193965*s_
    bl = -.0041960863*l_-.7034186147*m_+1.7076147010*s_
    return tuple(min(1, max(0, v)) for v in (r, g, bl))
def enc(v): return 12.92*v if v <= .0031308 else 1.055*v**(1/2.4)-.055
def dec(v): return v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4
def lum(rgb): r, g, b = (dec(v) for v in rgb); return .2126*r+.7152*g+.0722*b
def cr(a, b):
    la, lb = lum(a), lum(b)
    if la < lb: la, lb = lb, la
    return (la+.05)/(lb+.05)
def srgb(L, C, h): return tuple(enc(v) for v in oklch(L, C, h))
worlds = {}
for m in re.finditer(r'\[data-nox-world="(\w+)"\]\s*\{[^}]*?--w-bg-l:\s*([\d.]+);\s*--w-bg-c:\s*([\d.]+)', tk): worlds[m.group(1)] = (float(m.group(2)), float(m.group(3)))
m = re.search(r':root, \[data-nox-world="helion"\]\s*\{[^}]*?--w-bg-l:\s*([\d.]+);\s*--w-bg-c:\s*([\d.]+)', tk); worlds['helion'] = (float(m.group(1)), float(m.group(2)))
if len(worlds) != 5: print('worlds parsed', worlds); sys.exit(2)
pcts = set(re.findall(r'--mk-line:color-mix\(in srgb,var\(--mk-tx\) (\d+)%,var\(--mk-bg\)\)', open('src/market/market.css', encoding='utf-8').read() + open('src/tiles-market.css', encoding='utf-8').read()))
if len(pcts) != 1: print('mk-line definitions inconsistent/missing:', pcts); sys.exit(2)
PCT = int(pcts.pop())/100
bad = 0; worst = 99
for sch in ('night', 'day'):
    for w, (bl, bc) in worlds.items():
        for h in (40, 76, 185, 244, 303, 25):
            if sch == 'night': bg = srgb(bl, bc, h); sf = (srgb(bl+.045, bc, h), srgb(bl+.09, bc, h)); tx = srgb(.95, .012, h)
            else: bg = srgb(.975, .008, h); sf = (srgb(.995, .004, h), srgb(.955, .010, h)); tx = srgb(.22, .020, h)
            line = tuple(PCT*t+(1-PCT)*b for t, b in zip(tx, bg))
            for name, base in (('bg', bg), ('s1', sf[0]), ('s2', sf[1])):
                r = cr(line, base); worst = min(worst, r)
                if r < 3: bad += 1; print('FAIL', sch, w, h, name, round(r, 2))
# --nox-line (токен границы): альфа из tokens.css / scheme-day.css над bg и surface-2
an = float(re.search(r'--nox-line:\s*oklch\(\.86 \.02 var\(--h\) / ([\d.]+)\)', tk).group(1))
ad = float(re.search(r'--nox-line:\s*oklch\(\.30 \.020 var\(--h\) / ([\d.]+)\)', open('src/scheme-day.css', encoding='utf-8').read()).group(1))
for sch, a in (('night', an), ('day', ad)):
    for w, (bl, bc) in worlds.items():
        for h in (40, 76, 185, 244, 303, 25):
            if sch == 'night': bases = (srgb(bl, bc, h), srgb(bl+.09, bc, h)); ln = srgb(.86, .02, h)
            else: bases = (srgb(.975, .008, h), srgb(.955, .010, h)); ln = srgb(.30, .020, h)
            for nm, base in zip(('bg', 's2'), bases):
                r = cr(tuple(a*l+(1-a)*b for l, b in zip(ln, base)), base); worst = min(worst, r)
                if r < 3: bad += 1; print('FAIL nox-line', sch, w, h, nm, round(r, 2))
print('worst %.2f:1; fails=%d' % (worst, bad)); sys.exit(1 if bad else 0)
