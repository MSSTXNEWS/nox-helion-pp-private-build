#!/usr/bin/env python3
"""apps/dash из готовых блоков Tabler 1.8.2 (MIT, vendor/kits): разметка блоков дословно, демо-данные заменены на честное «Нет данных»."""
import re, pathlib
R = pathlib.Path(__file__).resolve().parents[1]
blocks = dict(re.findall(r'<template data-block="([^"]+)">(.*?)</template>', (R/'vendor/kits/blocks/tabler-blocks.html').read_text(), re.S))
def clean(h):
    h = re.sub(r'<!--.*?-->|<style>.*?</style>', '', h, flags=re.S)
    return h
def sub(h, pat, new, n=1): return re.sub(pat, new, h, count=n, flags=re.S)

head = clean(blocks['page-header'])
head = sub(head, r'Overview', 'Пульт')
head = sub(head, r'>Dashboard<', ' id="t">Состояние<')
head = sub(head, r'<div class="col-auto ms-auto d-print-none">.*?</div>\s*</div>\s*</div>\s*</div>\s*</div>', '</div></div></div>')

tiles = ''
for name in ['Состояние', 'Нагрузка', 'Очередь', 'События']:
    t = clean(blocks['stat-tile']); t = sub(t, r'132 Sales', '—'); t = sub(t, r'12 waiting payments', name + ': нет данных')
    t = sub(t, r'<svg.*?</svg>', '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 12h16"/></svg>')
    tiles += f'<div class="col-sm-6 col-lg-3">{t}</div>'

chart = clean(blocks['stat-chart'])
chart = sub(chart, r'Total Users', 'Динамика за неделю'); chart = sub(chart, r'75,782', '—')
chart = sub(chart, r'<div class="me-auto">.*?</span>\s*</div>', '')
chart = sub(chart, r'24,635 users increased from last month', 'Нет данных')
chart = sub(chart, r'aria-label="Total users" class="position-relative" id="chart-visitors"', 'aria-label="График за неделю" id="chart" style="height:240px"')

table = clean(blocks['table-card'])
table = sub(table, r'Basic table', 'События и расписание'); table = sub(table, r'<p class="card-subtitle">.*?</p>', '')
table = sub(table, r'<thead>.*?</thead>', '<thead><tr><th>Когда</th><th>Что</th><th>Кто</th><th>Статус</th></tr></thead>')
table = sub(table, r'<tbody>.*?</tbody>', '<tbody><tr><td colspan="4" class="text-secondary text-center py-5">Записей нет</td></tr></tbody>')

grid = clean(blocks['datagrid-card'])
grid = sub(grid, r'Base info', 'Паспорт')
items = ''.join(f'<div class="datagrid-item"><div class="datagrid-title">{k}</div><div class="datagrid-content">—</div></div>' for k in ['Модель', 'Память', 'Связь', 'Очередь', 'Версия', 'Проверено'])
a = grid.index('<div class="datagrid">')
grid = grid[:a] + f'<div class="datagrid">{items}</div></div></div>'

page = f'''<!doctype html><html lang="ru" data-bs-theme="dark"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>NOX · Пульт</title>
<link rel="stylesheet" href="../../vendor/kits/tabler/tabler.scoped.css">
<style>html,body{{margin:0;background:#120c09}}.kit-t{{--tblr-primary:#b06a2c;--tblr-primary-rgb:176,106,44;--tblr-body-bg:#120c09;--tblr-bg-surface:#1d130e;--tblr-border-color:#3a271a;--tblr-body-color:#f2e7d8;--tblr-secondary:#b59f88;--tblr-bg-surface-secondary:#24170f;padding:14px;min-height:100vh;background:#120c09;color:#f2e7d8}}.kit-t .card{{background:#1d130e;border-color:#3a271a}}</style></head>
<body><div class="kit-t" data-bs-theme="dark">{head}<div class="container-xl mt-3"><div class="row row-deck row-cards">{tiles}<div class="col-lg-8">{chart}</div><div class="col-lg-4">{grid}</div><div class="col-12">{table}</div></div></div></div>
<script src="../../vendor/echarts/echarts.min.js"></script><script>
var c=echarts.init(document.getElementById('chart'));c.setOption({{grid:{{left:30,right:8,top:10,bottom:24}},xAxis:{{type:'category',data:['Пн','Вт','Ср','Чт','Пт','Сб','Вс'],axisLabel:{{color:'#a8927c'}}}},yAxis:{{type:'value',min:0,max:100,axisLabel:{{color:'#a8927c'}},splitLine:{{lineStyle:{{color:'rgba(232,200,165,.16)'}}}}}},series:[{{type:'line',data:[]}}],graphic:{{type:'text',left:'center',top:'middle',style:{{text:'Нет данных',fill:'#c9b098'}}}}}});addEventListener('resize',function(){{c.resize()}});
var t=new URLSearchParams(location.search).get('t');if(t)document.getElementById('t').textContent=t;</script></body></html>'''
(R/'apps/dash/index.html').write_text(page)
(R/'apps/dash/app.json').write_text('{\n "id":"dash","title":"Пульт","entry":"index.html","license":"MIT","source":"Tabler 1.8.2 blocks (vendor/kits)","opens":true\n}\n')
