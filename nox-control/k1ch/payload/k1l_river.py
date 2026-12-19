#!/usr/bin/env python3
"""NOX «река фактов» + фазы сна (идеи #127/#128). Автономный модуль, демон сна не трогает.
Вход: swarm ledger + soul_memfs/lessons/derived_lessons.md. Выход: soul_memfs/facts/river_facts.json (provenance),
soul_memfs/dreams/<date>.md (дневник), state/mind/sleep_phases.json (конфиг фаз). Только детерминированная обработка."""
import json,os,pathlib,time,hashlib,collections,sys
R=pathlib.Path(os.environ.get('NOX_ROOT','/workspace/nox'))
def rows(p,n=2000):
    out=[]
    if p.exists():
        for ln in p.read_text(encoding='utf-8',errors='ignore').splitlines()[-n:]:
            try: out.append(json.loads(ln))
            except Exception: pass
    return out
def river(root=R):
    led=rows(root/'state/swarm/swarm_247_ledger.jsonl')
    fx=root/'soul_memfs/facts/river_facts.json'; fx.parent.mkdir(parents=True,exist_ok=True)
    old=json.loads(fx.read_text()) if fx.exists() else {'facts':{}}
    now=int(time.time()); obs=collections.defaultdict(list)
    for x in led:
        k=str(x.get('task_id') or x.get('handler') or 'unknown').split(':')[0][:60]
        obs[k].append((x.get('ts') or now,str(x.get('verdict')),bool(x.get('ok'))))
    facts=old['facts']
    for k,v in obs.items():
        n=len(v); okr=sum(1 for t in v if t[2])/n; last=max(t[0] for t in v if isinstance(t[0],(int,float))) if any(isinstance(t[0],(int,float)) for t in v) else now
        verdict=collections.Counter(t[1] for t in v).most_common(1)[0][0]
        prev=facts.get(k)
        state='stable' if n>=5 else 'observed'
        if prev and prev.get('verdict')!=verdict: prev.setdefault('superseded',[]).append({'verdict':prev['verdict'],'until':now}); 
        facts[k]={'n':n,'ok_rate':round(okr,3),'verdict':verdict,'state':state,'last_seen':last,'superseded':(prev or {}).get('superseded',[]),
                  'provenance':{'src':'swarm_247_ledger.jsonl','window':len(led),'sha12':hashlib.sha256(json.dumps(v,default=str).encode()).hexdigest()[:12]}}
    for k,f in facts.items():  # закрыть устаревшее: не видели >7 суток
        if now-(f.get('last_seen') or now)>7*86400 and f['state']!='closed': f['state']='closed'
    old['facts']=facts; old['updated']=now; fx.write_text(json.dumps(old,ensure_ascii=False,indent=1),encoding='utf-8')
    return {'facts':len(facts),'stable':sum(1 for f in facts.values() if f['state']=='stable'),'src_rows':len(led),'path':str(fx)}
def dream(root=R,rv=None):
    d=root/'soul_memfs/dreams'; d.mkdir(parents=True,exist_ok=True); day=time.strftime('%Y-%m-%d',time.gmtime())
    prev=sorted(d.glob('*.md'))[-1:]  # дневник читает следующая ночь
    txt=['# Дневник сна '+day,'- фаза consolidate: '+json.dumps(rv,ensure_ascii=False),
         '- предыдущая запись: '+(prev[0].name if prev else 'нет')]
    (d/(day+'.md')).write_text('\n'.join(txt)+'\n',encoding='utf-8'); return str(d/(day+'.md'))
def phases(root=R):
    p=root/'state/mind/sleep_phases.json'; p.parent.mkdir(parents=True,exist_ok=True)
    cfg={'window_msk':'02:00-06:00','phases':[{'name':'consolidate','impl':'organs/mind/river_dream.py:river','enabled':True},
      {'name':'dream_diary','impl':'organs/mind/river_dream.py:dream','enabled':True},
      {'name':'rem_high_temp','impl':'LLM tdecision/flint via :8290','enabled':False,'note':'включить владельцем: требует генерации'},
      {'name':'self_reflection','impl':'derived_lessons.md (body_bridge_and_sleep.digest_lessons)','enabled':True}],'ts':int(time.time())}
    p.write_text(json.dumps(cfg,ensure_ascii=False,indent=1),encoding='utf-8'); return str(p)
if __name__=='__main__':
    if os.path.exists(R/'channel/STOP'): print('STOP'); sys.exit(0)
    rv=river(); print(json.dumps({'river':rv,'dream':dream(R,rv),'phases':phases()},ensure_ascii=False))
