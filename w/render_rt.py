# -*- coding: utf-8 -*-
import json,re,collections,csv
from cards_el import EL as ELX
from cards_key import KEY
ELD=json.load(open('eldata.json')); INV=json.load(open('invmap.json')); ST=json.load(open('stats.json'))
rows=list(csv.DictReader(open('/home/claude/LINK_MATRIX.csv',encoding='utf-8'))); RM={r['id']:r for r in rows}
AG='агент-интегратор K1 (автор) + второй дешёвый агент-проверяющий (автор≠проверяющий, PRIN-007)'
OW='владелец (решение/слово) → затем агент-интегратор K1; проверяющий — второй агент'
def clean(s): return s.replace('\\','').replace('**','').strip()
out=[]
w=out.append
def card(id,title,f):
    w(f'### {id} — {title}')
    for k,v in f:
        w(f'- **{k}:** {v}')
    w('')
n_cards=0
# ---------- шапка
w('# REMAINING_TASKS — остаток задач NOX HELION (редакция v33, 19.12.2026)')
w('')
w('Редактор: главный редактор канона и паспорта. Режим: только чтение чужих документов; на K1 ничего не запускалось и не менялось; в репозиторий не пушилось. Источники: канон v3.2 (/tmp/cn/c.md, 7058 строк), pp_facts.md (res_lane-* K1, прочитано 20 из ~40 линий), pp_passport.md, pp_canon_links.json/.md, инвентарь «скачать/интегрировать», ТЗ дизайнера v2, замер реестра K1 (25 320).')
w('')
w('Правило ФАКТ (PRIN-007): `ФАКТ_НА_СЕРВЕРЕ` — только со ссылкой на res_lane-линию (или на квитанцию, процитированную в каноне); `НЕТ_НА_СЕРВЕРЕ` — только если линия доказывает отсутствие (MISSING/down/EMPTY/000/неизменный счётчик); всё остальное — `НЕ_ПРОВЕРЕНО`. Пометка «через EL-xx» значит, что статус унаследован от шага критического пути.')
w('')
w('## 0. Сводка чисел')
w('')
c=ST['fact']
w(f'- Всего строк в LINK_MATRIX.csv: **{ST["total"]}** (из них новых ID единого формата: **{ST["new"]}**).')
w(f'- Отметки: ФАКТ_НА_СЕРВЕРЕ **{c["ФАКТ_НА_СЕРВЕРЕ"]}**, НЕТ_НА_СЕРВЕРЕ **{c["НЕТ_НА_СЕРВЕРЕ"]}**, НЕ_ПРОВЕРЕНО **{c["НЕ_ПРОВЕРЕНО"]}**.')
w('- Карточек (≥10 строк): критический путь EL-01…EL-21 + EL-05a/b = 23; инвентарь P0/P1 = 50 (А: 29, Б: 21); ключевые узлы KEY = 14 → **87**.')
w('- Остальное: компактные таблицы по семействам (§5), инвентарь P2 (§6), TaskAdmin 5 421 незакрытых (§5.2).')
w('')
w('Шаги критического пути EL по факту K1: ФАКТ — EL-03, EL-04; НЕТ — EL-05, EL-06, EL-07, EL-08, EL-15, EL-16, EL-17 (+EL-05a); НЕ_ПРОВЕРЕНО — EL-01, 02, 09, 10, 11, 12, 13 (частично), 14, 18, 19, 20, 21 (+EL-05b). Закрытыми в canon_ids_count считались EL-03, 04, 11, 15: подтверждены 03 и 04; **11 — не подтверждён, 15 — опровергнут** (карантин пуст).')
w('')
w('Порядок работы (Парето): 1) KEY-003/001/002/006 (4 read-only проверки, час работы) → 2) EL-01, 02, 11 (развязка зависимостей, см. CANON_DELTA_v33 DLT-008) → 3) EL-08 + KEY-008 (4 473 записи) → 4) EL-05 в реализации «логический рой на готовом swarm_247» → 5) EL-17 (после проверки Smart Turn на русском) → 6) инвентарь P0 → 7) всё OWNER одним сообщением.')
w('')
# ---------- EL
w('## 1. Критический путь K1: EL-01…EL-21 (+EL-05a, EL-05b)')
w('')
def elcard(i):
    global n_cards
    base=i
    d=ELD.get(i)
    r=RM[i]
    x=ELX[i]
    if d is None:
        # варианты EL-05
        if i=='EL-05a':
            d=dict(task='Исполнить NOX_TURBO_ALL_ROLES_STUDIOS_UNCENSORED_V5 (отключение цензуры, :8500, :8290, 13 ролей, 7 студий, турбо-SQLite)',path='NOX_TASK_IN (Doc 1yw3gGnp…), K1-DRIVE-CHANNEL/IN/task_nox_turbo_v5.json + nox_turbo_all_roles_v5.sh',deps='EL-01',pass_='turbo_v5_receipt.json: status=PASS, uncensored_mode=true, atelier_uncensored_port_8500=true, swap_8290_open=true, studios_active=7, roles_wired=13, llm_live_probe.ok=true',rollback='не определён (пакет не исполнять)',gate='HOLD',blocks=0,linked='P-в, P-д, EL-16',line=1739)
        else:
            d=dict(task='Исполнить SUPER_FABRIC_WORM_V4: 1 Движок × 10 Подов × 100 Служб S00..S99 + Червь развёртывания моделей/pkg/features',path='organs/fabric/{services_100.json,nox_pod_runner.py,pod_bootstrap.py}, organs/worm/deploy_all_existing.py, /etc/supervisor/conf.d/nox_pod_{0..9}.conf',deps='—',pass_='super_worm_v4_receipt.json: status=PASS, checks_12_passed=12, 100 hb_S*.json, AS_BUILT_K1.json, ready_code_inventory.json, Pods 0/1/3 RUNNING с автоэскалацией до Pod 9',rollback='не определён в каноне',gate='OWNER',blocks=0,linked='P-д',line=1744)
    gate=clean(str(d['gate']))
    pri=r['приоритет']
    title=clean(d['task'])[:110]
    f=[('Цель',clean(d['task'])),
       ('Описание',f"Волна: {d.get('wave','—')}. Связанные ID: {clean(d['linked'])}. Строка канона: L{d['line']}. Блокирует транзитивно шагов: {d.get('blocks','?')}. Исполняет шаг: {clean(d['task'])[:60]}…"),
       ('Путь/порт/команда на K1',f"{clean(d['path'])}. Проверка (read-only): {x[0]}"),
       ('Критерий PASS',clean(d['pass_'])),
       ('Откат',clean(d['rollback'])),
       ('Зависимости (ID)',clean(str(d['deps']))+(' ; в каноне зависимость лишняя — см. CANON_DELTA_v33 DLT-008' if i in('EL-11','EL-17','EL-10','EL-15') else '')),
       ('Гейт',gate+(' (AUTO для агента; сырой print-патч запрещён — своя реализация)' if i in('EL-05','EL-06','EL-07') else '')),
       ('Статус факта',r['факт']),
       ('Доказательство',r['доказательство']),
       ('Риски',x[1]),
       ('Приоритет Парето',x[3]+f' [{pri}]'),
       ('Кто исполняет',x[2])]
    card(i,title,f)
    n_cards+=1
for i in ['EL-%02d'%k for k in range(1,22)]:
    elcard(i)
    if i=='EL-05':
        elcard('EL-05a'); elcard('EL-05b')
# ---------- INV
w('## 2. Инвентарь: P0/P1 (скачать — А; скачано, но не интегрировано — Б)')
w('')
w('Критерий PASS и откат для строк инвентаря канон не задаёт: ниже они **предложены редактором** (помечено «[предл.]») по типу объекта; при исполнении согласовать с интегратором.')
w('')
def kind(what):
    t=what.lower()
    if any(k in t for k in ('llama.cpp','ik_llama','llama-swap','nats-server','stable-diffusion.cpp','sd.cpp','sd-server')): return 'bin'
    if any(k in t for k in ('gguf','вес','qwen','flux','chroma','flint','t-search','model','модел','parakeet','smart-turn','vad','nemotron','gigaam','kokoro','tts','reranker','embedding','siglip','svod','свод')): return 'model'
    if any(k in t for k in ('npm','vendor','веб','плитк','sw.js','csp','pwa','shell','патч','tiles')): return 'web'
    if any(k in t for k in ('служб','selfheal','manager','pyworker','jupyter','guard','caddy')): return 'svc'
    return 'pkg'
PASS={'bin':'бинарь собран/скачан, sha256 совпал, `--version` отвечает; пробный старт на отдельном порту не влияет на :8104/:8290/:8200; canary-проба BODY до/после без деградации [предл.]',
'model':'файл на диске с sha256 из источника; загрузка в llama-server/swap с ответом на тестовый запрос; VRAM после загрузки оставляет ≥3 GiB резерва; запись в REGISTRY.json [предл.]',
'pkg':'версия в venv == заявленной; `python3 -I -c "import <модуль>"` OK; sha256 архива в /workspace/nox/pkg совпал; запись REGISTRY.json статус installed [предл.]',
'web':'сборка/патч применены в ветке; 1440 px и 390 px без JS-ошибок; INP ≤150 мс; Lighthouse-замер до/после приложен [предл., EL-18]',
'svc':'supervisorctl: RUNNING ≥10 мин; health OK; запись в journal.jsonl; чат не деградировал (YIELD ≤2 с) [предл.]'}
RB={'bin':'вернуть предыдущий бинарь и supervisor-конфиг из .bak; BODY :8104 не перезапускать без canary (риск A-06)','model':'вернуть прежний конфиг swap/supervisor из .bak; файлы весов не удалять без слова владельца (OWNER)','pkg':'`pip uninstall` в venv, снять запись REGISTRY.json (.bak), системный python не трогался','web':'откат ветки UI / git revert патча; прод не затрагивается без OD-05','svc':'supervisorctl stop + восстановление .conf из .bak; STOP-файл как рубильник'}
for key in sorted(INV):
    v=INV[key]
    if v['p'] not in('P0','P1'): continue
    k=kind(v['what'])
    gate=v['gate']
    who=AG if gate.startswith('AUTO') else OW if gate.startswith('OWNER') else 'никто до снятия HOLD; решение владельца (OWQ), затем агент-интегратор'
    deps=sorted(set(re.findall(r'\b(?:EL|OM|HYP|SP|V|E|W|LV|OD)-\d+\b',v['canon']+' '+v['block'])))
    deps=', '.join(deps) if deps else '—'
    if gate.startswith('OWNER'): deps+=' ; слово владельца (см. OWQ)'
    cmd={'bin':'/workspace/nox/bin или /workspace/nox/pkg/<каталог бинаря>; supervisor-конфиг роли; проверка: <bin> --version, ss -ltnp','model':'/workspace/nox/models/ (подкаталог по типу), staging /workspace/nox/pkg; проверка: ls -la, sha256sum, curl на порт роли','pkg':'staging /workspace/nox/pkg → venv; проверка: pip list | grep, python3 -I -c import','web':'репозиторий (ветки web-9plus / design-tiles-*), деплой на K1 :8081 только по OD-05','svc':'supervisorctl (/etc/supervisor/conf.d), логи /workspace/nox/state/selfheal'}[k]
    risks=f"Что мешает (инвентарь): {v['block']}. Общие: резервы ≥3 GiB VRAM/≥10 GiB RAM/≥22 GiB SSD; чат первым; лицензия: {v['lic']}"
    f=[('Цель',v['what'][:240]),
       ('Описание',f"Канон-ID: {v['canon']}. Где сейчас: {v['where']}"),
       ('Путь/порт/команда на K1',cmd),
       ('Критерий PASS',PASS[k]),
       ('Откат',RB[k]),
       ('Зависимости (ID)',deps),
       ('Гейт',gate),
       ('Статус факта',v['fact']),
       ('Доказательство',v['ev']),
       ('Риски',risks),
       ('Приоритет Парето',f"{v['p']} — "+('малые усилия/большая отдача, сейчас' if v['p']=='P0' else 'следующая волна')),
       ('Кто исполняет',who)]
    iid=key.replace('A-','INVA-').replace('B-','INVB-')
    # key like 'A-01' -> INVA-001
    card(f"INV{'A' if v['key'][0]=='A' else 'B'}-{int(v['key'][2:]):03d}",f"{v['what'][:90]}",f)
    n_cards+=1
# ---------- KEY
w('## 3. Ключевые узлы НЕТ/НЕ_ПРОВЕРЕНО (KEY)')
w('')
for k in KEY:
    f=[('Цель',k['goal']),('Описание',k['desc']),('Путь/порт/команда на K1',k['cmd']),('Критерий PASS',k['pas']),('Откат',k['rb']),('Зависимости (ID)',k['deps']),('Гейт',k['gate']),('Статус факта',k['fact']),('Доказательство',k['ev']),('Риски',k['risks']),('Приоритет Парето',k['pareto']),('Кто исполняет',k['who'])]
    card(k['id'],k['title'],f); n_cards+=1
# ---------- массовые реестры
w('## 4. Что не сделано вручную (честно)')
w('')
w(f'10-строчные карточки по всем ~25 тыс. записям вручную **невозможны**: 25 320 записей TaskAdmin × 10 строк = ≈253 тыс. строк текста; ещё {ST["total"]} строк в LINK_MATRIX. Ручные карточки сделаны только для критического пути, P0/P1 инвентаря и ключевых узлов (87). Остальное — компактные таблицы ниже + автогенератор (§7, описан, **не запускался**).')
w('')
w('## 5. Массовые реестры — компактные таблицы по семействам')
w('')
w('### 5.1 Семейства ID канона (числа из LINK_MATRIX.csv)')
w('')
w('| Семейство | Всего ID в матрице | ФАКТ | НЕТ | НЕ_ПРОВЕРЕНО | Правило генерации карточки / привязка к шагу |')
w('|---|---|---|---|---|---|')
rule={'OM':'шаг EL по колонке «Связанные ID» K1 (43 из 50 привязаны); цель/критерий — из строки J1; путь — organs/*, state/omni/*','HYP':'шаг EL-01…21 (38 привязаны); остальные 57 — по блоку G (домен) и приоритету P0/P1/P2 из индекса HYP','SP':'EL-14/18/19 (48 привязаны); остальные — по направлению I2','V':'EL-10/14/15/21 (23 привязаны); остальные — по блоку H2','E':'реестр ошибок: карточка = ошибка → задача исправления + критерий «readback»','W':'вау-решения W-01…20: каждая = шаг EL (W-11→EL-08, W-03→шина) ','SOUL':'самодописание D: 170 категорий → фазы Ф0–Ф3; тесты T-S01…170','LV':'LV-01…30: живые шаги, привязка к EL-11/12/13','WEB':'каталог WEB-001…177 (определено 48): статус из блока L-4 (160 «НЕ ПРОВЕРЕНО»)','OD':'решения владельца OD-01…30 → OWQ','BL':'20 блокеров/задач самодописания','RAG':'RAG-001…016 (L-3: 13 интегрировано в репо)'}
fam=ST['byfam']
for f_ in ['OM','HYP','SP','V','E','W','SOUL','LV','WEB','OD','BL','RAG','EL','F0','F1','F2','F3','SRV','VOI','SEC','INF','GFX','K1P','K1S','K1M','K1R','CONF','OPN','RSK','RUL','OWQ','INVA','INVB','DSN','DOC','KEY']:
    if f_ not in fam: continue
    d=fam[f_]; t=sum(d.values())
    w(f"| {f_} | {t} | {d.get('ФАКТ_НА_СЕРВЕРЕ',0)} | {d.get('НЕТ_НА_СЕРВЕРЕ',0)} | {d.get('НЕ_ПРОВЕРЕНО',0)} | {rule.get(f_,'по строке-источнику LINK_MATRIX.csv (ID, документ, строка канона)')} |")
w('')
w('Примечание: семейства OM/HYP/SP/V считаются по ID в тексте канона (определены строкой). «НЕТ» у OM — через EL-05/06/07/16/17/08 (квитанции MISSING); «ФАКТ» — через EL-03/04.')
w('')
w('### 5.2 TaskAdmin K1 (замер res_lane-ta7, 19.12 00:49Z)')
w('')
w('| Статус | Число | Что это | Правило генерации карточек |')
w('|---|---|---|---|')
for s,nn,d_,r_ in [('done',15175,'из них 13 685 с evidence, 1 146 ok=True в completed.jsonl; DONE без evidence — 1 490 (F2-03)','проверочная карточка: 1 490 → {подтверждён|REVIEW|HOLD_UNKNOWN}; остальные — выборочно'),
('obsolete',4690,'устаревшие; не работа','не генерировать; архив по правилу R-1'),
('needs_contract',4473,'нет контракта исполнения (W-11 Contract-forge)','карточка = контракт: цель/вход/выход/критерий/откат — генерируется из заголовка записи; ≥200/сутки (EL-08)'),
('open',719,'открытые','карточка по шаблону 12 полей из записи'),
('review_failed',172,'провал ревью','карточка: причина провала + повтор другим исполнителем'),
('needs_advisor',56,'нужен советник','эскалация в ADVISOR; карточка = вопрос'),
('foreground_open',1,'открыта в фоне','ручная'),
('foreground_closed',34,'закрыты','не карточки (в «незакрытых» не входят)')]:
    w(f'| {s} | {nn} | {d_} | {r_} |')
w('')
w('**Незакрытых = 719 + 4 473 + 172 + 56 + 1 = 5 421.** Число «5 455» = 5 421 + 34 foreground_closed — так считать нельзя (CONF-029). Сумма: 15 175 + 4 690 + 4 473 + 719 + 172 + 56 + 34 + 1 = 25 320 ✓.')
w('')
w('Прочие массовые числа канона: HOLD (nox_unhold, 18.12 14:19Z, режим diagnose) 5 668 = AUTO 51 + ADVISOR 5 593 + OWNER 24; черновиков «код 5101» — 4 449 (swarm_100ch queue 4449 = done 4449 на 19.12); канон→реестр: canon_ids 1 227, registry_tokens 6 598, covered 26, gap_cards 1 201 (res_lane-cg3).')
w('')
w('## 6. Инвентарь P2 (компактно)')
w('')
w('| ID | Что | Гейт | Факт | Блокер |')
w('|---|---|---|---|---|')
for key in sorted(INV):
    v=INV[key]
    if v['p']!='P2': continue
    iid=f"INV{v['key'][0]}-{int(v['key'][2:]):03d}"
    w(f"| {iid} | {v['what'][:110]} | {v['gate'][:20]} | {v['fact']} | {v['block'][:120]} |")
w('')
w('## 7. Автогенератор карточек (описание; НЕ запускался)')
w('')
w('Назначение: получить 12-строчные карточки для needs_contract (4 473), open (719), review_failed (172), needs_advisor (56) и OM/HYP/SP/V без ручного труда.')
w('1. Вход (только чтение): `state/task_admin/registry.json` (через TaskAdmin API, не прямое чтение при записи), `LINK_MATRIX.csv`, канон v3.2.')
w('2. Для каждой записи берётся: id, заголовок, family, ссылки (колонка «связан_с»), путь/порт (колонка K1), гейт, приоритет, факт.')
w('3. Поля цель/описание/критерий/откат/риски формируются **шаблоном семейства** (§5.1) + ссылкой на исходную строку канона; пустые поля = `HOLD_UNKNOWN` (не заглушки: PRIN-007).')
w('4. Проход двух дешёвых агентов: автор карточки ≠ проверяющий; проверяющий сверяет путь/порт с K1 (read-only) и ставит ФАКТ/НЕТ/НЕ_ПРОВЕРЕНО.')
w('5. Выход: `state/proposals/cards/<family>.jsonl` (не в реестр!), запись в реестр — только через TaskAdmin с operation_receipt (F1-06), бэкап registry.json (F0-04).')
w('6. Квота: волны 5→15→30, cap=3 (решение владельца), чат первым, STOP ≤1 с; скорость регулируется OmniGovernor после EL-06.')
w('7. Контроль качества: выборка 2% вручную, метрика «0 карточек без критерия и без отката», 0 DONE без evidence_level.')
w('')
w('## 8. Проверить на K1 (read-only) — выполняет владелец/интегратор')
w('')
chk=[
"nvidia-smi --query-gpu=index,name,memory.total,memory.used,temperature.gpu --format=csv   # KEY-003, CONF-025",
"for i in 1 2 3; do curl -s -o /dev/null -w '%{http_code}\\n' http://127.0.0.1:8200/v1/models; sleep 20; done   # KEY-001",
"ps -eo pid,etime,args | grep -i promoter | grep -v grep; supervisorctl status | grep -i promot   # KEY-002",
"cat /workspace/nox/state/swarm/swarm_247_status.json; cat /workspace/nox/state/swarm/channels_100_status.json   # KEY-006",
"free -g; cat /sys/fs/cgroup/pids.max   # KEY-006",
"ss -ltnp | grep -E ':879[0-9]|:8500|:8081|:8300|:8097|:8210|:9109'   # KEY-004, порты EL-16/18/09",
"supervisorctl status   # весь список 64; K1S-001",
"supervisorctl status nox_drive_channel nox_control_poll; find /workspace/nox -name 'NOX_CHANNEL_30S*' -exec stat -c '%y %n' {} \\;   # EL-01",
"ls -la /workspace/nox/state/omni/ /workspace/nox/state/omni/backups/ | tail -20; sha256sum -c по seed_20261219_0025.tgz   # EL-04, EL-05",
"ls /workspace/nox/state/ | grep -i -E 'governor|swarm_10k|worm|fabric|turbo|as_built'   # EL-05a/b, EL-06, EL-07",
"cat /workspace/nox/state/task_admin/status.json   # KEY-008, EL-08",
"curl -s :8290/running; cat /workspace/nox/config/llama-swap-canon-v6.yaml | head -80   # EL-11",
"ls -la /workspace/nox/models/flux /workspace/nox/models/judge /workspace/nox/models/svod /workspace/nox/models/cascade17/*   # EL-10, INVA-001, INVB-001/002/004",
"ls /workspace/nox/tools/mcp_quarantine/ /workspace/nox/soul_memfs/ /workspace/nox/state/mind/   # EL-13, EL-15",
"curl -s -o /dev/null -w '%{http_code}\\n' :8115/v7/lexicon; ls /workspace/nox/features/voice/   # EL-17",
"cat /workspace/nox/features/REGISTRY.json | python3 -I -c 'import json,sys;d=json.load(sys.stdin);print(len(d));print([ (k,v.get(\"status\")) for k,v in (d.items() if isinstance(d,dict) else enumerate(d))][:25])'   # CONF-031 ik_llama HOLD",
"tail -n 40 /workspace/nox/state/unhold/OWNER_QUEUE.md; crontab -l; cat /etc/cron.d/*   # OWQ, cron seed",
"tail -n 30 /workspace/nox/state/mind/moderation_journal.jsonl   # KEY-009",
"ls /workspace/nox/state/selfheal/hb_*.json | wc -l; grep -l NOT_IMPLEMENTED /workspace/nox/state/selfheal/hb_*.json   # KEY-005",
"df -h /workspace; free -g; ls -la /workspace/nox/models | head -40   # блок «кандидаты на удаление» инвентаря: сначала ls/lsof, SHA — только затем решение владельца",
"На Диске (не K1): состояние NOX_TASK_IN (Doc 1yw3gGnp…) и K1-DRIVE-CHANNEL/IN/task_nox_turbo_v5.*  # INVB-013, EL-05a",
]
for c_ in chk: w('- `'+c_.split('   #')[0]+'`'+('  ←'+c_.split('   #')[1] if '   #' in c_ else ''))
w('')
w('Не проверено мной: любые состояния K1 вне 20 прочитанных res-линий (остальные ~20 линий — sw1–3, hd1, ver1, chk1, t6, q36 и др. — не читались); полный текст паспорта FINAL1 (8 МБ) читался помощником по заголовкам и счётчикам; ЕИЛ, ФИНАЛ-2, Каталог 91, Реестр ТЗ, ONEMIND 555, список 91 роли, матрица CSV — Drive-ID не получены, сверка по ним выполнена только через цитаты в каноне.')
open('/home/claude/REMAINING_TASKS.md','w',encoding='utf-8').write('\n'.join(out))
print(n_cards,len(out))
