# -*- coding: utf-8 -*-
"""build_selfwork_full.py: полный сид очереди саморабота NOX (tasks.jsonl + distribution.json -> selfwork_seed_full.jsonl).
Формат selfwork.py: {id,type,desc,files}. Включает ВСЕ открытые ID, кроме gated(обучение)/HOLD/paused/historical и карточек, требующих живого сервера/браузера/внешних API.
Порядок: Парето (P0/P1 ядра, по одной карточке) -> M-способности -> S-функции души -> C10G-описания -> остальное; пачки по 8-12.
Уже засеянные id (selfwork_seed.jsonl: сами id и ID внутри пачек canon-*) пропускаются. Только стейджинг, обучение не включается."""
import json,re,os,collections
D=os.path.dirname(os.path.abspath(__file__)); RZ=os.path.join(D,'..','razum'); ST=os.path.join(D,'..','studii')
T=[json.loads(l) for l in open(D+'/tasks.jsonl',encoding='utf-8')]
seed=[json.loads(l) for l in open(D+'/selfwork_seed.jsonl',encoding='utf-8')]
seen_ids={s['id'] for s in seed}
def tok(x): return set(re.findall(r'(?<![\w-])[A-Z][A-Z0-9]*(?:[- ][A-Z0-9]+)*(?![\w-])',x))
covered=set(seen_ids)
for s in seed:
    if s['id'].startswith('canon-'):
        for t in T:
            if re.search(r'(?<![\w-])'+re.escape(t['id'])+r'(?![\w-])',s['desc']): covered.add(t['id'])
GUARD='Работай ТОЛЬКО в стейджинге (applied=false), живое не меняй, обучение не включай. Опирайся на текст карточки канона; не выдумывай API/файлы. '
LIVE=re.compile(r'браузер|Playwright|внешн\w+ (API|сервис)|живо\w+ сервер|реальн\w+ (сервер|браузер|API)|скриншот|на сервере K1|по сети|OAuth|API-ключ|облачн',re.I)
CODE=re.compile(r'реализ|код|скрипт|функци|тест|модул|измерител|прогон|реестр',re.I)
def ex(p,base): return os.path.isfile(os.path.join(base,p))
KW=[(r'свод|консилиум|совет|арбитр',['razum/svod.py','razum/council_run.py','razum/svod_ext.py']),
    (r'памят|воспомин|контекст',['razum/memory.py','razum/longctx.py','razum/projmem.py']),
    (r'рефлекс|запрет|гард',['razum/reflex.py']),
    (r'план|цел',['razum/planner.py']),
    (r'рассужд|вывод|довод',['razum/reasoning.py','razum/reasoning2.py']),
    (r'отмен|аренд|очеред',['razum/cancel.py']),
    (r'модел|загрузк|роль|реестр',['razum/router.py','razum/roles.py']),
    (r'голос|STT|TTS|речь',['studii/voice.py','studii/voice_ext.py']),
    (r'юрист|юридич|закон',['studii/legal.py','studii/legal_ext.py']),
    (r'студи|кино|видео|фото|изображ|музык',['studii/studio.py','studii/cinema_ext.py']),
    (r'обучен|корпус',['studii/train_infra.py']),
    (r'WEB|интерфейс|вкладк|экран|чат',['razum/web_bridge.py','razum/smart_chat.py'])]
def files_for(t):
    i=t['id']; txt=' '.join([t['title'],t['action'],t['area']]); out=[]
    if re.match(r'M\d+$',i): out=['razum/abilities_registry.py']+(['razum/abilities_memory.py'] if re.search('памят',txt,re.I) else ['razum/abilities_reason.py'] if re.search('рассужд|вывод',txt,re.I) else ['razum/abilities_plan.py'] if re.search('план',txt,re.I) else ['razum/abilities_self.py'])
    elif re.match(r'S\d+$',i): out=['razum/selfcore.py','razum/abilities_self.py']
    elif i.startswith(('NX10-RZN','NX10-SVD')): out=['razum/svod.py']
    for pat,fs in KW:
        if len(out)>=3: break
        if re.search(pat,txt,re.I): out+= [f for f in fs if f not in out][:2]
    ok=[f for f in out if ex(f.split('/',1)[1],RZ if f.startswith('razum') else ST)]
    return ok[:3]
MIND=re.compile(r'рассужд|свод|на весах|независим\w+ источник|консилиум|волн|памят|калибр|рефлекс|арбитр|довод|вывод|совет',re.I)
SELFW=re.compile(r'генерац\w+ (кода|тест)|самодопис|самопровер|ревью|self-?build|план\w* задач|планиров|саморабот|самоулучш|писать (свой )?код|тест-?генер|selfcore|selfimprove',re.I)
def cls(t):
    x=' '.join([t['title'],t['action'],t['area'],t['section_name']])
    return 0 if (SELFW.search(x) or MIND.search(x)) else 1
def tier(t):
    i=t['id']
    if t['rank']<=1.5: return 0
    if re.match(r'M\d+$',i): return 1
    if re.match(r'S\d+$',i): return 2
    if i.startswith('C10G-'): return 3
    return 4
def eligible(t):
    if t['owner'] in('gated','HOLD'): return False,'gated/HOLD'
    if t['status'] in('paused_by_owner','historical'): return False,t['status']
    if t['id'] in covered: return False,'уже засеян'
    if (len(t['action'].strip())<25 and len(t['close_criterion'].strip())<25) or (t['id'].startswith('C10G-') and not t['close_criterion'].strip()): return False,'описательная (нет проверяемого действия)'
    if LIVE.search(' '.join([t['title'],t['action'],t['control_input'],t['close_criterion']])): return False,'живое (сервер/браузер/внешний API)'
    return True,''
skip=collections.Counter(); el=[]
for t in T:
    ok,why=eligible(t)
    if ok: el.append(t)
    elif why!='gated/HOLD' and why!='уже засеян' or t['owner'] not in('gated','HOLD'): skip[(t['owner'],why)]+=1
def card(t,full):
    a=t['action'] if full else t['action'][:230]; cc=t['close_criterion'] if full else t['close_criterion'][:190]
    s='%s [%s%s]: %s. Действие: %s Критерий закрытия: %s'%(t['id'],t['priority'] or 'без P',', ТРЕБУЕТ РЕВЬЮ' if t['needs_review'] else '',t['title'][:140],a,cc)
    if full: s+=' Контрольный вход: %s Подтверждение: %s'%(t['control_input'],t['confirmation'])
    return s
out=[]
el.sort(key=lambda t:(cls(t),tier(t),t['rank'],t['section'],t['area'],t['id']))
groups=collections.OrderedDict()
for t in el:
    tr=tier(t); cl=cls(t)
    if tr==0: out.append(dict(id=t['id'],type='code' if t['owner'] in('code_razum','code_studii','models','web') and CODE.search(t['action']+t['title']) else 'task',
        desc=(GUARD+'Канон v10, '+card(t,True))[:4500],files=files_for(t),_o=(cl,tr,t['rank'],0),prio=cl))
    else: groups.setdefault((cls(t),tr,t['owner'],t['section'],t['area']),[]).append(t)
n=0
for (cl,tr,own,sec,area),lst in groups.items():
    step=12 if tr==3 else 8 if tr in(1,2) else 10
    for i in range(0,len(lst),step):
        part=lst[i:i+step]; n+=1
        fl=[]
        for t in part:
            for f in files_for(t):
                if f not in fl: fl.append(f)
        d=GUARD+'Канон v10, раздел %s (%s), блок «%s», %d карточек. Для КАЖДОГО ID сделай: разбор (что требует карточка), черновик решения/кода или плана проверки, критерий закрытия и риск. Не заявляй о готовности. Карточки: '%(sec,part[0]['section_name'],area,len(part))+' || '.join(card(t,False) for t in part)
        out.append(dict(id='full-C%dT%d-%s-%04d'%(cl,tr,own,n),type='code' if own!='nox_selfwork' and tr in(1,2) else 'task',desc=d[:4800],files=fl[:3],_o=(cl,tr,min(t['rank'] for t in part),n),prio=cl))
out.sort(key=lambda s:s['_o'])
with open(D+'/selfwork_seed_full.jsonl','w',encoding='utf-8') as f:
    for s in out: s.pop('_o'); f.write(json.dumps(s,ensure_ascii=False)+'\n')
cnt=collections.Counter(); ids=0
byt=collections.Counter(); 
for s in out:
    k=s['id'].split('-')[0] if s['id'].startswith('full') else 'single'
    cnt[(s['id'].split('-')[1] if s['id'].startswith('full') else 'single')]+=1
print('единиц очереди',len(out),dict(cnt),'ID охвачено',len(el))
print('пропущено (не gated/HOLD):',dict(skip))
json.dump(dict(units=len(out),ids_covered=len(el),previously_covered=len(covered),skipped={'%s|%s'%k:v for k,v in skip.items()}),open(D+'/selfwork_seed_full.stats.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
