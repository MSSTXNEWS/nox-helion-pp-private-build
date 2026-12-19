#!/usr/bin/env python3
"""Реестр лицензий vendor → src/licenses/registry.json. Лицензия определяется по тексту файла в vendor/licenses/ (ключевые слова),
если файла нет — «не найдено» (не выдумывается). Решение владельца 02.12/19.12: GPL/AGPL/NC допустимы — такие записи помечаются accepted."""
import os, re, json, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V = os.path.join(ROOT, 'vendor'); L = os.path.join(V, 'licenses')
MAP = {'codemirror': ['codemirror', 'codemirror-vim'], 'cytoscape': ['cytoscape'], 'dexie': ['dexie'], 'driver': ['driverjs'], 'echarts': ['echarts'],
 'excalidraw': ['mermaid-to-excalidraw'], 'fonts': ['fontsource-OFL'], 'forcegraph3d': ['3d-force-graph'], 'fuse.mjs': ['fuse'], 'gridstack': ['gridstack'],
 'hljs': ['highlightjs'], 'jszip': ['jszip'], 'katex': ['katex'], 'konva': ['konva'], 'litegraph': ['litegraph'], 'marked.esm.js': ['marked'], 'mathjs': ['mathjs'],
 'media-chrome': ['media-chrome'], 'mermaid': ['mermaid'], 'milkdown': ['milkdown'], 'motion': ['motion'], 'papaparse': ['papaparse'], 'pdfjs': ['pdfjs'],
 'pdnd': ['pragmatic-dnd'], 'plyr': ['plyr'], 'purify.es.mjs': ['dompurify'], 'shaka': ['shaka'], 'tiptap': ['tiptap'], 'turndown': ['turndown'], 'uplot': ['uplot'],
 'wavesurfer': ['wavesurfer', 'wavesurfer-multitrack'], 'webawesome': [], 'tesseract': [], 'three': [], 'postprocessing': [], 'qrcode': [], 'pptxgenjs': [], 'epubjs': [],
 'vad-web': [], 'nox-worlds': [], 'world': []}
SKIP = {'licenses', 'sw.src.js'}
def spdx(t):
    t = t[:6000]
    if re.search(r'GNU AFFERO', t, re.I): return 'AGPL-3.0'
    if re.search(r'GNU GENERAL PUBLIC', t, re.I): return 'GPL'
    if re.search(r'Apache License', t) and re.search(r'Version 2\.0', t): return 'Apache-2.0'
    if re.search(r'Mozilla Public', t): return 'MPL-2.0'
    if re.search(r'SIL OPEN FONT', t, re.I): return 'OFL-1.1'
    if re.search(r'BSD 3-Clause|Redistribution and use', t): return 'BSD-3-Clause' if re.search(r'Neither the name', t) else 'BSD-2-Clause'
    if re.search(r'Permission is hereby granted, free of charge', t) or re.search(r'\bMIT\b', t): return 'MIT'
    if re.search(r'ISC License', t): return 'ISC'
    return 'не определена по тексту'
def build():
    out = []
    for e in sorted(os.listdir(V)):
        if e in SKIP: continue
        files = [f for f in MAP.get(e, []) if os.path.exists(os.path.join(L, f + '.LICENSE'))]
        paths = [os.path.join(L, f + '.LICENSE') for f in files]
        d = os.path.join(V, e)
        if os.path.isdir(d): paths += [os.path.join(d, n) for n in sorted(os.listdir(d)) if re.search(r'licen[sc]e|copying|attrib', n, re.I) and os.path.isfile(os.path.join(d, n))]
        spd = sorted({spdx(open(q, errors='replace').read()) for q in paths})
        rec = {'path': 'vendor/' + e, 'licenseFiles': [os.path.relpath(q, ROOT) for q in paths], 'spdx': spd or ['не найдено'],
               'status': 'есть файл лицензии' if paths else 'файл лицензии не найден — сверить с источником'}
        if any(s in ('GPL', 'AGPL-3.0') for s in spd): rec['accepted'] = 'принято владельцем 02.12/19.12 (GPL/AGPL/NC допустимы)'
        out.append(rec)
    return out
if __name__ == '__main__':
    r = build(); json.dump({'generated': 'tools/gen_licenses.py', 'note': 'лицензия — по тексту файла; без файла «не найдено», не выдумывается', 'items': r}, open(os.path.join(ROOT, 'src/licenses/registry.json'), 'w'), ensure_ascii=False, indent=1)
    print(len(r), 'записей;', sum(1 for x in r if x['spdx'] == ['не найдено']), 'без файла лицензии')
