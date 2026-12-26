#!/usr/bin/env python3
"""Column runner. Read-only probes, append-only receipts. Never restarts, kills, edits models or secrets.
usage: nox_px.py [--root /workspace/nox] [--filter PREFIX] check|summary
State per canon LXXXIV axes: DONE_PROVEN is never set by hand or by a port/file probe.
  NO_DEFINITION  ID exists only inside a range -> nothing to execute
  NEEDS_BINDING  has text, but no handler/path/port known
  PARTIAL        file present and/or port answers (not proof of the function)
  UNAVAILABLE    bound, probe failed
  DONE_PROVEN    owner_acceptance receipt state/nox_px/acceptance/<ID>.json {"ok":true,"evidence":...}"""
import sys,os,json,time,socket,hashlib,argparse,collections
ap=argparse.ArgumentParser();ap.add_argument('cmd',choices=['check','summary']);ap.add_argument('--root',default='/workspace/nox');ap.add_argument('--filter',default='')
a=ap.parse_args()
here=os.path.dirname(os.path.abspath(__file__));out=os.path.join(a.root,'state/nox_px');os.makedirs(out,exist_ok=True)
rows=[json.loads(x) for x in open(os.path.join(here,'column.jsonl'))]
rows=[r for r in rows if r['id'].startswith(a.filter)]
if os.path.exists(os.path.join(a.root,'STOP')): sys.exit('STOP flag present: nothing done')
cache={}
def port(p):
    if p not in cache:
        s=socket.socket();s.settimeout(0.3);cache[p]=s.connect_ex(('127.0.0.1',p))==0;s.close()
    return cache[p]
def run(r):
    acc=os.path.join(out,'acceptance',r['id']+'.json')
    try:
        j=json.load(open(acc))
        if j.get('ok') is True and j.get('evidence'): return 'DONE_PROVEN',{'acceptance':acc}
    except (OSError,ValueError): pass
    if r['def']=='RANGE': return 'NO_DEFINITION',{}
    if not (r['ports'] or r['paths']): return 'NEEDS_BINDING',{}
    ev={'files':{p:os.path.isfile(os.path.join(a.root,p)) for p in r['paths']},'ports':{p:port(p) for p in r['ports']}}
    return ('PARTIAL' if any(ev['files'].values()) or any(ev['ports'].values()) else 'UNAVAILABLE'),ev
res=[(r,*run(r)) for r in rows]
if a.cmd=='check':
    ts=int(time.time())
    with open(os.path.join(out,f'receipts-{ts}.jsonl'),'w') as f:
        for r,st,ev in res:
            line={'px':r['px'],'state':st,'src':r['src'],'evidence':ev,'ts':ts}
            line['sha']=hashlib.sha256(json.dumps(line,sort_keys=True).encode()).hexdigest()[:16]
            f.write(json.dumps(line)+'\n')
c=collections.Counter(st for _,st,_ in res)
print('total',len(res),dict(c))
