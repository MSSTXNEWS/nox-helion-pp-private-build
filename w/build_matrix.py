# -*- coding: utf-8 -*-
import json,re,csv,collections,sys
sys.path.insert(0,'.')
from newids2 import NEW, F,N,U
pp=json.load(open('/home/claude/pp_canon_links.json'))
L=open('/tmp/cn/c.md',encoding='utf-8').read().split('\n')
def clean(s): return s.replace('\\','').replace('**','')
ids=pp['ids']
# части канона по строкам
parts=[(1,'Шапка/навигация'),(22,'Часть A'),(137,'Часть B'),(193,'Часть C'),(895,'Часть D'),(1733,'Часть K(v3)'),(1795,'Часть J'),(1919,'Часть I'),(2104,'Часть H'),(2289,'Часть G'),(4012,'Часть E'),(4139,'Часть F'),(5522,'Часть L'),(5715,'Часть M'),(6011,'Часть N'),(6706,'Часть Q(v3.1)'),(6945,'Часть K(тело v3)'),(6954,'Часть O'),(6987,'Часть P'),(7043,'Часть R')]
def part(line):
    p=parts[0][1]
    for s,n in parts:
        if line>=s: p=n
    return p
NAMED=[('ONEMIND','ONEMIND 555'),('КАТАЛОГ 91','Каталог 91'),('ФИНАЛ-2','ФИНАЛ-2'),('ФИНАЛ-1','PASSPORT FINAL1'),('PASSPORT','PASSPORT'),('ЕИЛ','ЕИЛ'),('MASTER','MASTER BODY SPEC'),('PER-ID','PASSPORT PER-ID'),('ROLES91','Список 91 роли'),('91 роли','Список 91 роли'),('MATRIX','Матрица CSV (MODEL_LOAD_MATRIX)'),('MODEL_LOAD','Матрица CSV (MODEL_LOAD_MATRIX)'),('24/7','24/7 (SEQ/самодописание)'),('SEQ','24/7 (SEQ)'),('реестр ТЗ','Реестр ТЗ')]
def named(txt):
    s=set()
    for k,v in NAMED:
        if k in txt: s.add(v)
    return sorted(s)
# EL-статусы факта
EL={
'EL-01':(U,'нет res-линии по nox_drive_channel/nox_control_poll; supervisor 60/64 RUNNING (res_lane-live9) этого не доказывает'),
'EL-02':(U,'selfheal/selfimprove RUNNING (res_lane-swa9), hb OK 66/NOT_IMPLEMENTED 34 (res_lane-meas1); health life/advisor_scan не снимался'),
'EL-03':(F,'res_lane-ca1 (el03: registry true, hpcc true, vad true, bytes 7444, 00:24Z 19.12); res_lane-inv4 (REGISTRY 20 записей)'),
'EL-04':(F,'res_lane-el04 (canary_20261219_0025.tgz, seed_20261219_0025.tgz, 00:25Z); res_lane-cron1 (nox_seed_backup syntax OK)'),
'EL-05':(N,'res_lane-ca1 (omni_v3_receipt: MISSING, 00:24Z 19.12)'),
'EL-06':(N,'res_lane-ca1 (governor_live: MISSING)'),
'EL-07':(N,'res_lane-ca1 (swarm_10k: MISSING)'),
'EL-08':(N,'res_lane-ta7: needs_contract 4473 = значению 18.12 (движения нет)'),
'EL-09':(U,'нет res-линии; по канону P-г HOLD'),
'EL-10':(U,'нет res-линии; веса свода (models/judge,svod) не вскрыты'),
'EL-11':(U,'нет res-линии, подтверждающей боевой режим; :8290 up (live9), swap-yaml есть (inv4), warm=candidate not running (swa9); Flint в res-линиях не упомянут'),
'EL-12':(U,'нет res-линии'),
'EL-13':(U,'частично: soul=daily,lessons; sleep_report_latest.md, sleep_schedule.json, organism_sleep.json (res_lane-ca1); критерий «Сон дня+git diff+T7» не доказан'),
'EL-14':(U,'нет res-линии'),
'EL-15':(N,'res_lane-ca1 (el15: EMPTY/MISSING) — критерий «1 MCP-инструмент в карантине» не выполнен'),
'EL-16':(N,'res_lane-live9 (8500:down); res_lane-inv4 (models/flux 0)'),
'EL-17':(N,'res_lane-ca1 (el17: lexicon "", v7_lexicon_port "000")'),
'EL-18':(U,'нет res-линии (:8081 не пробовался)'),
'EL-19':(U,'нет res-линии'),'EL-20':(U,'нет res-линии'),'EL-21':(U,'нет res-линии'),
}
def expand(txt):
    out=set()
    for m in re.finditer(r'\b([A-Z][A-Z0-9]{0,9})-(\d+)(?:\s*(?:\.\.|…)\s*(?:[A-Z][A-Z0-9]{0,9}-)?(\d+))?',txt):
        fam,a,b=m.group(1),m.group(2),m.group(3)
        w=len(a)
        if b:
            for n in range(int(a),int(b)+1): out.add(f'{fam}-{n:0{w}d}')
        else: out.add(f'{fam}-{a}')
    return out
el_links=collections.defaultdict(set)
for e in pp['el_matrix']:
    for i in expand(e['linked']): el_links[i].add(e['id'])
def line_cells(n):
    return [clean(c).strip() for c in L[n-1].split('|')]
# критпуть EL-данные
ELDATA={}
for e in pp['el_matrix']:
    c=line_cells(e['line'])
    ELDATA[e['id']]=dict(line=e['line'],wave=e['wave'],linked=e['linked'],task=c[4] if len(c)>4 else '',path=c[5] if len(c)>5 else '',deps=e['deps'],pass_=e['pass_'],rollback=e['rollback'],gate=e['gate'],blocks=pp['el_blocks_transitive'].get(e['id'],'?'))
json.dump(ELDATA,open('eldata.json','w'),ensure_ascii=False,indent=1)
PATH=re.compile(r'(/(?:workspace|etc|var|opt|home)/[\w./\-{}*,]+|\b(?:state|organs|features|models|services|ops|eval|tools)/[\w./\-{}*]+|:\d{4,5}\b)')
def fact_for(i,fam):
    els=el_links.get(i,set())
    if i in EL: return EL[i]
    if els:
        sts={EL[e][0] for e in els if e in EL}
        if len(sts)==1 and U not in sts:
            st=sts.pop(); ev='через '+'/'.join(sorted(els))+': '+EL[sorted(els)[0]][1]
            return st,ev
        return U,'связан с '+'/'.join(sorted(els))+' (статусы шагов разные/не доказаны)'
    if i=='BLK-K1-01': return F,'по тексту канона Q-G1 (res_sv-launch-5, 18.12): NATIVE_IDENTITY СНЯТ; мной квитанция не перечитана'
    if i=='PRIN-007': return U,'принцип/правило, не серверный объект'
    return U,'нет res-линии по этому ID (pp_facts: прочитано 20 lane; канон квитанций по ID не содержит)'
rows=[]
def addrow(**k):
    base=dict(id='',тип='',семейство='',название='',документ='',строка_канона='',связан_с='',документы_паспорта_и_др='',путь_порт_K1='',гейт='',приоритет='',факт='',доказательство='',новый_ID='Нет',заметка='')
    base.update(k); rows.append(base)
defined=[k for k,v in ids.items() if v['defs']]
bad_fams={'BSD','GPL','LGPL','AGPL','CC','OLDAP','MPL','GLM','A3B','FINAL','E','TZ37','CODE','REL','NOX200','START','ROUTE','WOW50','O2','A1','CAP'}
for i in sorted(defined,key=lambda x:(x.split('-')[0],x)):
    v=ids[i]; fam=v['family']
    d0=next((d for d in v['defs'] if d['kind']=='row'),v['defs'][0]); ln=d0['line']
    if i in ELDATA: ln=ELDATA[i]['line']; d0=dict(d0,title=ELDATA[i]['task'][:140])
    txt=clean(L[ln-1])
    related=sorted(expand(txt)-{i})[:10]
    e=el_links.get(i,set())
    st,ev=fact_for(i,fam)
    gate=''
    if i in ELDATA: gate=clean(ELDATA[i]['gate'])
    else:
        cells=[c for c in txt.split('|') if c.strip()]
        lc=cells[-1].strip() if cells else ''
        mg=re.match(r'^(OWNER|AUTO|HOLD)\b',lc)
        if mg and '|' in txt: gate=lc[:40]
    if not gate and e: gate='/'.join(sorted({clean(ELDATA[x]['gate']).split()[0] for x in e if x in ELDATA}))+' (по EL)'
    if not gate: gate='НЕ_УКАЗАН'
    pm=re.search(r'\bP([0-3])\b',txt); prio='P'+pm.group(1) if pm and i not in ELDATA else ('P0 (крит. путь)' if i in ELDATA and i<='EL-08' else 'P1 (крит. путь)' if i in ELDATA and i<='EL-13' else 'P2 (крит. путь, ворота владельца)' if i in ELDATA else None) or ('(по EL) P0' if any(x in ('EL-01','EL-02','EL-03','EL-04','EL-05','EL-06','EL-07','EL-08','EL-11') for x in e) else 'НЕ_УКАЗАН')
    paths=sorted(set(PATH.findall(txt)))[:3]
    if not paths and e: paths=sorted({p for x in e for p in PATH.findall(ELDATA[x]['path'])})[:3]
    if i in ELDATA: paths=[clean(ELDATA[i]['path'])[:160]]
    cnt=len(v['defs'])
    addrow(id=i,тип='ID канона',семейство=fam,название=(d0['title'][:140] if d0.get('title') else txt[:140]),документ=part(ln),строка_канона=ln,связан_с='; '.join(related+sorted(e)),документы_паспорта_и_др='; '.join(named(txt)),путь_порт_K1='; '.join(paths) if paths else 'в строке канона не указан',гейт=gate,приоритет=prio,факт=st,доказательство=ev,заметка=(f'определён {cnt}× (строки {", ".join(str(d["line"]) for d in v["defs"][:5])})' if cnt>1 else ''))
# висячие (реальные ID) и range-only
real_dang=[d for d in pp['dangling_strict'] if d.split('-')[0] not in bad_fams and not d.startswith('ACT-')]
rng=[d for d in pp['range_only']]
seen={r['id'] for r in rows}
for i in sorted(real_dang):
    if i in seen: continue
    v=ids.get(i,{}); ml=(v.get('mention_lines') or [0])[0]
    st,ev=fact_for(i,i.split('-')[0])
    addrow(id=i,тип='ВИСЯЧИЙ (упомянут, не определён в каноне)',семейство=i.split('-')[0],название='определения в каноне нет',документ=part(ml) if ml else '',строка_канона=ml,связан_с='',путь_порт_K1='не указан',гейт='НЕ_УКАЗАН',приоритет='НЕ_УКАЗАН',факт=st,доказательство=ev,заметка='создать определение или привязать к внешнему реестру (см. CANON_DELTA_v33)')
    seen.add(i)
for i in sorted(rng):
    if i in seen: continue
    st,ev=fact_for(i,i.split('-')[0])
    fam=i.split('-')[0]
    v=ids.get(i,{}); ml=(v.get('mention_lines') or [0])[0]
    addrow(id=i,тип='ID внутри диапазона (своей строки нет)',семейство=fam,название='задан диапазоном',документ=part(ml) if ml else '',строка_канона=ml,путь_порт_K1='не указан',гейт='НЕ_УКАЗАН',приоритет='НЕ_УКАЗАН',факт=st,доказательство=ev,заметка='диапазон: явная строка отсутствует')
    seen.add(i)
# новые ID
for n in NEW:
    addrow(id=n['id'],тип=n['typ'],семейство=n['id'].split('-')[0],название=n['name'][:300],документ=n['doc'],строка_канона=n['line'],связан_с=n['links'],путь_порт_K1=n['path'],гейт=n['gate'],приоритет=n['prio'],факт=n['fact'],доказательство=n['ev'],новый_ID='Да')
# ключевые узлы
from cards_key import KEY
for k in KEY:
    fk=F if k['fact'].startswith('ФАКТ') else N if k['fact'].startswith('НЕТ') else U
    addrow(id=k['id'],тип='ключевой узел (карточка REMAINING_TASKS)',семейство='KEY',название=k['title'],документ='REMAINING_TASKS.md',связан_с=k['deps'],путь_порт_K1=k['cmd'][:150],гейт=k['gate'],приоритет=k['pareto'][:2],факт=fk,доказательство=k['ev'],новый_ID='Да')
# инвентарь
inv=json.load(open('inv.json'))
INVOV={'A-01':(N,'res_lane-inv4: models/flux пусто (0)'),'A-02':(N,'res_lane-inv4: models/flux пусто (0)'),
'A-07':(F,'ik_llama процесс :8111 alias nox-a1 запущен (res_lane-c1); запись REGISTRY HOLD:entry_not_found — устарела (CONF-031)'),
'A-08':(U,':8290 up (res_lane-live9); политика/ttl/hooks не доказаны'),
'B-05':(F,'8120 Llama-Guard и 8121 nox_guard_q3 запущены (res_lane-c1, px2); callback в проде не доказан (код: px2)'),
'B-06':(N,'nox_model_manager STOPPED, jupyter/pyworker EXITED (res_lane-live9); nox_selfheal STOPPED — дубль по R2'),
'B-09':(F,'res_lane-ca1 el03: registry/hpcc/vad true'),'B-11':(F,'res_lane-inv4: REGISTRY.json 20 записей (число подтверждено; статусы записей не перечитаны)'),
'B-01':(U,'Flint в res-линиях не упомянут'),'B-02':(U,'нет res-линии; каталог SEARCH существует (inv4)'),
'B-13':(U,'состояние NOX_TASK_IN на Диске не перепроверялось'),}
INVMAP={}
for k,pref in (('A','INVA'),('B','INVB')):
    for r_ in inv[k]:
        iid=f'{pref}-{r_["n"]:03d}'; key=f'{k}-{r_["n"]:02d}'
        st,ev=INVOV.get(key,(U,'нет res-линии; «где сейчас» из инвентаря: '+r_['where'][:160]))
        INVMAP[iid]=dict(r_,fact=st,ev=ev,key=key)
        addrow(id=iid,тип='инвентарь '+('А (нужно скачать)' if k=='A' else 'Б (скачано, не интегрировано)'),семейство=pref,название=r_['what'][:200],документ='inventory_download_vs_integrate.md',строка_канона=r_['canon'][:60],связан_с='; '.join(sorted(expand(r_['canon']+' '+r_['block']))[:10]),путь_порт_K1=('; '.join(PATH.findall(r_['where']+' '+r_['block']))[:120] or 'см. инвентарь'),гейт=r_['gate'][:30],приоритет=r_['p'],факт=st,доказательство=ev,новый_ID='Да',заметка=f'прежний ID инвентаря {key.replace("B","Б")}')
json.dump(INVMAP,open('invmap.json','w'),ensure_ascii=False)
# DSN
ds=[]
for l in open('/home/claude/DESIGNER_TZ_v2.md',encoding='utf-8'):
    m=re.match(r'^### (DSN-\d+) · (.*)',l)
    if m: ds.append((m.group(1),m.group(2).strip()))
for i,t in ds:
    addrow(id=i,тип='карточка ТЗ дизайнера',семейство='DSN',название=t[:200],документ='DESIGNER_TZ_v2.md',строка_канона='',путь_порт_K1='ветка web-9plus / :8081 (EL-18)',гейт='НЕ_УКАЗАН (см. карточку)',приоритет='НЕ_УКАЗАН',факт=U,доказательство='веб-ветки в репо; на K1 не проверялось (EL-18: нет res-линии)')
# документы
DOCS=[('NOX PASSPORT FINAL1 (редакция 17.12, управляющее дополнение)','113ArG_QO481PXdU60R1rIxE7vTKWPqKGGTeqGfq2SWM'),('NOX_PASSPORT_FINAL1_100000_CURRENT_BUILD_2026-12-12.md (полный, ~8 МБ)','1nnnZVO4jFC7H9UEBMC1gva3Wbpmf3m4j'),('NOX PASSPORT PER-ID (1/2)','1ZTjp8INoP-t7WCIRKFi80om66CivQmTtpbV26UtU96c'),('NOX PASSPORT PER-ID (2/2)','1NVHF2LJuVjJIwGIvj3RidwMUpTzS7Wi1YFIEwd2mxGw'),('Паспорт · Приложение C (CAN-CODE)','1TUVvJt_OUwOtdF7JFPeSO3rlnrmWW7YpiDe4e0aYAVE'),('NOX HELION — MASTER BODY & INTELLIGENCE EXECUTION SPEC v17.12.2026','1PWjclBzZKMUr49h3_8sNcZJuvXLeq-CIoCqbams7LfU'),('Канон v3 живой Doc','1gwjlBXZVYXWzhTqAmn-ZVs5rUa_DpyBUGPWZHs7pWYA'),('Каталог готового кода v2 (Часть L)','10721QfgKgcyfiW4YB1A4YMVcPiDxBM0Ch7kE-zhW'),('Душа (Часть N)','1s-rG6ibtTpZQnn9GkwWpNTS1DlaPSDAEnoKDsUfS9EQ'),('Самодописание 24/7 v2','1IxQ4oBp (префикс)'),('Каталог кода (аудит)','1kPwO2hm (префикс)'),('Ошибки ChatGPT E/W','1W2BCa5A (префикс)'),('Канал K1 (res_*.json)','1uocEL27qSheNOS5KXT_-z0HlYDE4TrHQ'),('NOX_TASK_IN','1yw3gGnp1UHAcppK3cb_UInKMod94XTSNzSaaxm4JMW0'),
('ЕИЛ 17.12','ID Drive не получен (поиск помощников не вернул)'),('ФИНАЛ-2 КАНОН','ID Drive не получен'),('Каталог 91','ID Drive не получен'),('Реестр ТЗ','ID Drive не получен'),('ONEMIND 555','ID Drive не получен'),('Список 91 роли (ROLES91)','ID Drive не получен'),('Матрица CSV (MODEL_LOAD_MATRIX)','ID Drive не получен'),('24/7 (SEQ)','ID Drive не получен')]
for n,(t,did) in enumerate(DOCS,1):
    addrow(id=f'DOC-{n:03d}',тип='документ',семейство='DOC',название=t,документ=did,путь_порт_K1='—',гейт='READ-ONLY (не править)',приоритет='—',факт=U,доказательство='документ Диска; серверного носителя нет',новый_ID='Да',заметка='читать/не править; дельты — в /home/claude')

# PER-ID паспорта (локальная копия /home/claude/NOX_PASSPORT_PER_ID.tsv)
csv.field_size_limit(10**9)
canon_txt=open('/tmp/cn/c.md',encoding='utf-8').read().replace('\\','')
pr=csv.reader(open('/home/claude/NOX_PASSPORT_PER_ID.tsv',encoding='utf-8'),delimiter='\t'); ph=next(pr)
byid={r_['id']:r_ for r_ in rows}
n_in=0;n_per=0
for x in pr:
    if not x or len(x)<13: continue
    pid=x[0]; n_per+=1
    cw=re.findall(r'CAN-[A-Z]+-\d+',x[12])
    lk=sorted(set(re.findall(r'\b[A-Z][A-Z0-9]{1,6}-[A-Z0-9]{1,6}(?:-\d+)?\b',x[9])))[:6]
    pth=sorted(set(re.findall(r'(:\d{4,5}|/fn/[\w-]+|nox/[\w/.]+)',x[8])))[:3]
    inc=pid in canon_txt
    if inc: n_in+=1
    if pid in byid:
        byid[pid]['документы_паспорта_и_др']=(byid[pid]['документы_паспорта_и_др']+'; ' if byid[pid]['документы_паспорта_и_др'] else '')+'PASSPORT PER-ID (локальная копия tsv)'
        byid[pid]['заметка']=(byid[pid]['заметка']+' | ' if byid[pid]['заметка'] else '')+'есть и в PER-ID (статус паспорта: '+x[11][:30]+')'
        continue
    addrow(id=pid,тип='ID паспорта PER-ID',семейство=pid.split('-')[0],название=x[5][:140],документ='NOX_PASSPORT_PER_ID.tsv (локальная копия)',строка_канона='есть в каноне' if inc else 'в каноне нет',связан_с='; '.join(lk+cw[:4]),документы_паспорта_и_др='PASSPORT PER-ID',путь_порт_K1='; '.join(pth) or 'в карточке паспорта не указан',гейт='статус паспорта: '+x[11][:40],приоритет='НЕ_УКАЗАН',факт=U,доказательство='на K1 не проверялось; в паспорте статус '+x[11][:40],новый_ID='Нет',заметка='crosswalk CAN-*: '+(', '.join(cw[:3]) if cw else 'нет'))
print('PER-ID',n_per,'в каноне',n_in)
json.dump({'per':n_per,'in_canon':n_in},open('perid.json','w'))

cols=list(rows[0].keys())
with open('/home/claude/LINK_MATRIX.csv','w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=cols); w.writeheader(); w.writerows(rows)
cnt=collections.Counter(r['факт'] for r in rows)
byfam=collections.defaultdict(collections.Counter)
for r in rows: byfam[r['семейство']][r['факт']]+=1
json.dump({'total':len(rows),'fact':cnt,'byfam':{k:dict(v) for k,v in byfam.items()},'new':sum(1 for r in rows if r['новый_ID']=='Да'),'types':collections.Counter(r['тип'] for r in rows)},open('stats.json','w'),ensure_ascii=False,indent=1)
print(len(rows),cnt,len(ds),len(real_dang),len(rng))
