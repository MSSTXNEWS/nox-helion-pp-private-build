#!/usr/bin/env python3
"""Реестр страниц (CSV) → data/sitemap.json. Запуск: python3 tools/gen_sitemap.py <реестр.csv>"""
import csv, json, re, sys, os, zlib
ROOT = os.path.join(os.path.dirname(__file__), '..')
rd = lambda p: open(os.path.join(ROOT, p), encoding='utf-8').read()
routes = set(re.findall(r"\bid:\s*'([^']+)'", rd('src/routes.js') + rd('src/nx13/catalog.js')))
reg = json.loads(rd('apps/studio/reg.js').split('window.REG=', 1)[1].strip().rstrip(';'))
def studio_code(sid):
    for x in reg:
        c = x['c']
        if c == sid: return c
        m = re.match(r'([A-Z]+)-(\d+)[–-](\d+)$', c); n = re.match(r'([A-Z]+)-(\d+)$', sid)
        if m and n and m[1] == n[1] and int(m[2]) <= int(n[2]) <= int(m[3]): return c
LAYOUT = {'chat':'chat','consilium':'chat','translate':'trio','biz':'table','memory':'table','legal':'doc','docs':'doc','research':'doc','study':'doc','present':'doc',
  'dash':'dash','live':'dash','system':'dash','hud':'dash','rates':'dash','weather':'dash','hub':'hub','search':'hub','settings':'hub','news':'hub','events':'table','people':'table'}
SECTIONS = [  # 10 верхних разделов по ТЗ И-1.1; порядок правил = приоритет
    ('pc', r'\bpc\b|пк|систем|сервер|статус|диспетч|загрузк|установ|настро|тело|здоров|инцидент|самолеч|сенсор|железо|устройств'),
    ('study', r'обучен|учёб|академ|эволюц|training|study|навык|skill|повтор'),
    ('know', r'памят|знани|книг|документ|анализ|атлас|поиск|исслед|research|docs|memory|факт|источник|архив|истори|журнал|читал'),
    ('people', r'чат|резонанс|разговор|присутств|люди|команд|team|role|роли|перевод|контакт|совет|консили|голос|persona'),
    ('biz', r'бизнес|маркет|финанс|crm|юр|legal|прав|продаж|проект|okr|риск|решени'),
    ('fun', r'кино|игр|game|музык|звук|развлеч|миры|world|фабрика|комикс|мечт'),
    ('world', r'погод|курс|новост|карт|мир|страны|news|rates|weather|геополит'),
    ('create', r'дизайн|арт|фото|видео|писат|литерат|сайт|приложен|код|рисов|ателье|студи|архитект|конструктор|холст|доска|draw|atl|std'),
    ('mind', r'разум|brain|мозг|сознан|личност|кто я|обсерват|univers|unv|эффект|сцен'),
    ('work', r'.'),
]
ART = [('translate', r'перевод'), ('legal', r'юр|legal|прав'), ('music', r'музык|звук'), ('video', r'видео|кино|монтаж|анимац'), ('photo', r'фото|арт|галер'),
       ('writer', r'писат|литерат|комикс|книг|story'), ('code', r'код|code|разработ|игр|вайб'), ('voice', r'голос|voice'), ('memory', r'памят|memory'),
       ('training', r'обучен|учёб|академ|study'), ('consilium', r'консили|совет|судь|роли|team'), ('research', r'поиск|исслед|research|факт'), ('dispatcher', r'диспетч|статус|сервер|дашборд|инцидент'),
       ('board', r'доска|канбан|бизнес|crm|финанс|курс'), ('notes', r'замет|дневник|журнал'), ('docs', r'документ|анализ|docs|pdf'), ('projects', r'проект|систем|установ|пк'),
       ('chat', r'чат|резонанс|разговор|присутств'), ('studio', r'дизайн|сайт|приложен|архитект'), ('home', r'главн|мир|погод'), ('', r'.')]
SPREAD = 'home studios chat board code consilium dispatcher docs legal memory music notes photo projects research studio training translate video voice writer'.split()
pick = lambda rules, text: next(k for k, rx in rules if re.search(rx, text, re.I))
pages, seen = [], set()
for r in csv.DictReader(open(sys.argv[1], encoding='utf-8-sig'), delimiter=';'):
    pid, way, typ = r['ID'].strip(), r['Маршрут'].strip(), r['Тип'].strip()
    if pid in seen: pid = pid + '-' + str(sum(p['id'].startswith(pid) for p in pages) + 1)
    seen.add(pid)
    open_url = ''
    m = re.match(r'#/([^/]+)(?:/(.+))?$', way)
    if m and m[1] in routes: open_url = way
    elif way.startswith('apps/studio'):
        c = studio_code(r['ID'].strip())
        if c: open_url = 'apps/studio/index.html#' + c
    kind = os.path.basename(r['Стартовый код']).replace('.html', '')
    name = r['Страница'].strip()
    unnamed = 'отдельного названия' in name
    if unnamed:
        n = re.match(r'(.*?) \((\d+) из (\d+)', name)
        if n: name = f'{n[1]} {n[2]}/{n[3]}'
    pages.append({'id': pid, 'title': name, 'group': typ, 'state': r['Состояние'], 'open': open_url, 'layout': LAYOUT.get(kind, 'studio'),
                  'sec': pick(SECTIONS, f"{name} {pid} {kind}"), 'art': pick(ART, f"{name} {pid} {kind} {r['Движки (архив)']}") or SPREAD[zlib.crc32(pid.encode()) % len(SPREAD)], 'engine': r['Движки (архив)'], 'template': r['Шаблоны (архив)'], **({'unnamed': True} if unnamed else {})})
os.makedirs(os.path.join(ROOT, 'data'), exist_ok=True)
json.dump(pages, open(os.path.join(ROOT, 'data/sitemap.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(len(pages), 'pages;', sum(bool(p['open']) for p in pages), 'with working link')
