# -*- coding: utf-8 -*-
"""build_canon_tasks.py: канон NOX v10 (pdftotext -layout NOX_HELION_Edinyi_kanon_v10.pdf canon.txt) -> tasks.jsonl, distribution.json, selfwork_seed.jsonl.
Берутся ТОЛЬКО карточки с блоком «Действие» (реальные ID канона; ничего не выдумывается). Обучение не включается: gated=только учёт.
Запуск: python3 build_canon_tasks.py canon.txt [outdir]"""
import re,json,collections
import sys,os
SRC=sys.argv[1] if len(sys.argv)>1 else 'canon.txt'; OUT=sys.argv[2] if len(sys.argv)>2 else os.path.dirname(os.path.abspath(__file__))
L=open(SRC,encoding='utf-8').read().split('\n')
n=len(L)
IDRX=re.compile(r'^([A-Z][A-Z0-9]*(?:[- ][A-Z0-9]+)*)\s*$')
secrx=re.compile(r'^(NX10-S\d\d)\s+/\s+(?!Раздел)(.+?)\s*$')
FIELDS=['Действие','Контрольный вход','Критерий закрытия','Контрпроверка','Подтверждающий материал','Состояние в источнике','Область проверки','Родительская задача','Зависимости']
noise=re.compile(r'^(\x0c|NOX HELION\s+/|\d+ декабря 2026|3 декабря 2026)')
secat=[None]*n;cs=None
for i,l in enumerate(L):
    m=secrx.match(l)
    if m: cs=(m.group(1),m.group(2))
    secat[i]=cs
def isid(s):
    s=s.strip()
    return bool(IDRX.match(s)) and any(c.isdigit() for c in s) and len(s)<=30
FINAL=('Область проверки','Родительская задача','Зависимости')
LINKRX=re.compile(r'^(Документ Google|Таблица Google|Презентация Google|[\w.-]+\.[a-z]{2,}(/\S*)?)$')
starts=[i for i,l in enumerate(L) if l.strip()=='Действие']
def header(a):
    """блок ID/название/вид перед «Действие» (с переходом через разрыв страницы). -> (индекс первой строки, блок)"""
    j=a-1
    while j>=0 and (not L[j].strip() or noise.match(L[j])): j-=1
    blk=[]
    while j>=0 and L[j].strip() and not noise.match(L[j]) and len(blk)<9: blk.append(L[j].strip());j-=1
    blk=list(reversed(blk))
    if len(blk)<2:
        while j>=0 and (not L[j].strip() or noise.match(L[j])): j-=1
        pre=[]
        while j>=0 and L[j].strip() and not noise.match(L[j]) and len(pre)<9: pre.append(L[j].strip());j-=1
        blk=list(reversed(pre))+blk
    return j+1,blk
cards=[];bad=[]
HD=[header(a) for a in starts]
for si,a in enumerate(starts):
    hs,blk=HD[si]
    if len(blk)<2: bad.append(a);continue
    cid=blk[0];kind=blk[-1];title=' '.join(blk[1:-1])
    end=HD[si+1][0] if si+1<len(starts) else n
    cur=None;buf=collections.OrderedDict();blanks=0
    for k in range(a,max(end,a+1)):
        s=L[k].strip()
        if not s: blanks+=1;continue
        if noise.match(L[k]): continue
        if s in FIELDS: cur=s;buf[cur]=[];blanks=0;continue
        if cur in FINAL and blanks>=2: break   # конец карточки: после последнего поля пустой разрыв
        blanks=0
        if secrx.match(L[k]): continue
        if LINKRX.match(s) and cur in FINAL: break
        if cur: buf[cur].append(s)
    cards.append(dict(id=cid,sec=secat[a],title=title,kind=kind,f={x:' '.join(y) for x,y in buf.items()}))

# ================= классификация =================
import json, collections
def parse_kind(k):
    p=[x.strip() for x in k.split(' / ')]
    pr=p[-1] if re.fullmatch(r'P[0-3]',p[-1] or '') else ''
    if pr: p=p[:-1]
    return (p[0] if p else ''), (p[1] if len(p)>1 else ''), pr
def status_of(st):
    s=(st or '').lower()
    if 'пауза' in s or 'отложено' in s: return 'paused_by_owner'
    if 'историческ' in s: return 'historical'
    if 'проверено локально' in s: return 'verified_local_partial'
    return 'open'   # ни одна карточка не имеет подтверждённого закрытия
GATED=re.compile(r'LoRA|дообуч|fine-?tun|\bSFT\b|\bDPO\b|\bTRAIN|обучени[ея]\s+(весов|ученик|модел|LoRA|на ночь)|обучать\s+вес|Контур обучения|переобуч',re.I)
OWNER=re.compile(r'решени[ея] владельц|разрешени[ея] владельц|допуск[а-я]* владельц|утвержд[а-я]* владельц|согласи[ея] владельц|ПАУЗА|ОТЛОЖЕНО ВЛАДЕЛЬЦЕМ',re.I)
HW=re.compile(r'приёмка K1|K1 открыт|на (реальн\w+ )?K1\b(?! не)|реальн\w+ (веса|GPU|K1)|выбранн\w+ генеративн\w+ вес|на (реальн\w+ )?(GPU|железе)|требует\w* (реальн|отдельн)\w* (прогон|веса|K1|GPU|сервер)',re.I)
MOD=re.compile(r'GGUF|квантов|докачк|бенчмарк|реестр[а-я]* моделей|роль модели|роли в банке|банк[а-я]* моделей|менеджер[а-я]* (моделей|загрузок)|загрузк[а-я]* модел|скачива',re.I)
WEBX=re.compile(r'интерфейс|вкладк|страниц[аы] (WEB|интерфейс)|экран\w* (чат|настрой)|\bUI\b|HTML|CSS|тем[аы] оформ',re.I)
STUD=re.compile(r'голос|\bSTT\b|\bTTS\b|студи|юрист|юридич|кино|видео|музык|вайб|vibe|субтитр|дубляж|PPTX|PDF-отчёт',re.I)
RAZ=re.compile(r'свод|консилиум|памят|рефлекс|советник|арбитр|рассужден|контекст|волн',re.I)
SEC_RAZ={'NX10-S03','NX10-S05','NX10-S06','NX10-S07','NX10-S10','NX10-S11','NX10-S15','NX10-S16','NX10-S17','NX10-S18','NX10-S19','NX10-S21'}
SEC_STU={'NX10-S08','NX10-S23','NX10-S24'}
SEC_MOD={'NX10-S20','NX10-S22','NX10-S25'}
LIVE=re.compile(r'устан|деплой|развернуть|перезапуст|служб[ауые]|прод|живой|удал|миграц|замен[ауи]|переключ|systemd|боевой',re.I)
def classify(c):
    typ,area,pr=parse_kind(c['kind']); f=c['f']; sec=c['sec'][0] if c['sec'] else ''
    txt=' '.join([c['title'],f.get('Действие',''),f.get('Критерий закрытия',''),area])
    scope=f.get('Область проверки','')+' '+f.get('Состояние в источнике','')+' '+c['kind']
    cid=c['id']
    if GATED.search(c['title']+' '+f.get('Действие','')+' '+area): return 'gated','обучение: только учёт, не запускать'
    if OWNER.search(scope) or status_of(f.get('Состояние в источнике',''))=='paused_by_owner': return 'HOLD','решение владельца/пауза'
    if (not (cid.startswith(('NX10-RZN','NX10-SVD')) and cid!='NX10-SVD-04')) and (HW.search(f.get('Состояние в источнике','')+' '+scope) or re.search(r'генеративн\w+ вес',c['title']+' '+f.get('Действие',''))) and not re.search(r'не требуется|CPU, автономно|синтетическ',scope):
        return 'HOLD','нужен сервер K1/GPU/веса для подтверждения'
    if cid.startswith('WEB') or 'каталога WEB' in c['kind'] or area in('Клиент Резонанса','Веб-эксплуатация','Читалка Резонанса'): return 'web',''
    if sec in SEC_MOD or area in('Менеджер моделей','Диспетчер моделей','Реестр моделей','Владелец реестра моделей','Менеджер загрузок','Служба загрузки','Роутер моделей','Диспетчер моделей и памяти','Диспетчер ресурсов','Приёмка производительности'): return 'models',''
    if cid.startswith(('NX10-RZN','NX10-SVD')) or sec in SEC_RAZ: return 'code_razum',''
    if sec in SEC_STU: return 'code_studii',''
    # прочие (UC, главы, идеи, сверка ТЗ, индексы): по содержанию, иначе -> саморабота NOX
    if MOD.search(txt): return 'models',''
    if WEBX.search(txt): return 'web',''
    if STUD.search(txt): return 'code_studii',''
    if RAZ.search(txt) and cid.startswith('NX10'): return 'code_razum',''
    return 'nox_selfwork',''
PRIO={'P0':0,'P1':1,'P2':2,'':3}
CORE=re.compile(r'свод|консилиум|памят',re.I)
def score(c,typ_pr):
    s=PRIO[typ_pr]
    if c['id'].startswith(('NX10-RZN','NX10-SVD')) or (c['sec'] and c['sec'][0] in('NX10-S05','NX10-S07','NX10-S15')) or CORE.search(c['title']): s-=0.5
    return s
def main():
    tasks=[]
    for c in cards:
        typ,area,pr=parse_kind(c['kind']); f=c['f']; cat,why=classify(c)
        tasks.append(dict(id=c['id'],section=(c['sec'] or ['',''])[0],section_name=(c['sec'] or ['',''])[1],title=c['title'],kind=typ,area=area,priority=pr or None,
            action=f.get('Действие',''),control_input=f.get('Контрольный вход',''),close_criterion=f.get('Критерий закрытия',''),counter_check=f.get('Контрпроверка',''),
            confirmation=f.get('Подтверждающий материал',''),source_state=f.get('Состояние в источнике',''),scope=f.get('Область проверки',''),
            parent=f.get('Родительская задача',''),deps=f.get('Зависимости',''),status=status_of(f.get('Состояние в источнике','')),
            owner=cat,owner_note=why,rank=score(c,pr),needs_review=bool(LIVE.search(f.get('Действие','')+' '+c['title']))))
    tasks.sort(key=lambda t:(t['rank'],t['section'],t['id']))
    with open(OUT+'/tasks.jsonl','w',encoding='utf-8') as fo:
        for t in tasks: fo.write(json.dumps(t,ensure_ascii=False)+'\n')
    dist={k:[] for k in('code_razum','code_studii','models','web','nox_selfwork','HOLD','gated')}
    for t in tasks: dist[t['owner']].append(t['id'])
    roles={'code_razum':'кодер A (свод/чат/память/рефлекс)','code_studii':'кодер B (голос/студии/юрист/обучение-инфра)','models':'разведчик (докачка/роли/бенчи)','web':'дизайнер','nox_selfwork':'NOX на своих моделях (разбор/черновики/проверки; только стейджинг, ревью)','HOLD':'нужен сервер/веса/решение владельца','gated':'обучение — НЕ запускать'}
    pc=lambda k:dict(collections.Counter((t['priority'] or '-') for t in tasks if t['owner']==k))
    out=dict(source='NOX_HELION_Edinyi_kanon_v10.pdf (Drive 1_fTl2LRBSuagvPtoDaAXX4CVh5L3C6Lu)',total=len(tasks),
        counts={k:len(v) for k,v in dist.items()},priorities={k:pc(k) for k in dist},roles=roles,ids=dist,
        note='Порядок tasks.jsonl = Парето (P0/ядро свод-консилиум-память первыми). Ни одна карточка не закрыта: подтверждений нет.')
    json.dump(out,open(OUT+'/distribution.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
    # ---- сид очереди саморабота (формат selfwork.py: id,type,desc,files)
    GUARD='Работай ТОЛЬКО в стейджинге, живое не меняй. Опирайся на текст карточки канона; не выдумывай API/файлы. '
    seed=[];chunk=collections.defaultdict(list)
    for t in tasks:
        if t['owner'] in('gated','HOLD'): continue
        if t['id'].startswith('NX10-') and t['owner']!='nox_selfwork' or (t['id'].startswith('NX10-') and t['owner']=='nox_selfwork'):
            rv='[ТРЕБУЕТ РЕВЬЮ] ' if t['needs_review'] else ''
            d=('Канон v10, задача %s (%s, %s): %s. %sДействие: %s Контрольный вход: %s Критерий закрытия: %s Подтверждение: %s '%(t['id'],t['priority'] or 'без P',t['owner'],t['title'],rv,t['action'],t['control_input'],t['close_criterion'],t['confirmation']))
            ty='code' if t['owner'] in('code_razum','code_studii','models','web') and re.search(r'реализ|код|скрипт|функци|тест|модул|измерител|прогон|реестр',t['action']+t['title'],re.I) else 'task'
            fl=[]
            if t['id'].startswith(('NX10-RZN','NX10-SVD')): fl=['razum/svod.py']
            seed.append(dict(id=t['id'],type=ty,desc=(rv+GUARD+d)[:3500],files=fl,rank=t['rank']))
        elif t['owner']=='nox_selfwork':
            chunk[(t['section'],t['area'])].append(t)
    for (sec,area),lst in sorted(chunk.items()):
        for i in range(0,len(lst),12):
            part=lst[i:i+12]; ids=[x['id'] for x in part]
            body='; '.join('%s: %s -> закрытие: %s'%(x['id'],x['title'][:110],x['close_criterion'][:140]) for x in part)
            d=GUARD+'Канон v10, раздел %s (%s), блок «%s». Для каждого ID из списка сделай черновик плана проверки (что сверить, какой артефакт приложить, риск), без исполнения и без заявлений о готовности. %s'%(sec,part[0]['section_name'],area,body)
            seed.append(dict(id='canon-%s-%s-%02d'%(sec,re.sub(r'\W+','',area)[:12] or 'x',i//12+1),type='task',desc=d[:3500],files=[],rank=min(x['rank'] for x in part)+0.3))
    seed.sort(key=lambda s:s['rank'])
    with open(OUT+'/selfwork_seed.jsonl','w',encoding='utf-8') as fo:
        for s in seed: s.pop('rank',None); fo.write(json.dumps(s,ensure_ascii=False)+'\n')
    print(json.dumps(out['counts'],ensure_ascii=False),'seed',len(seed))
main()
