#!/usr/bin/env python3
"""Canon -> column.jsonl: one record per ID (patch-local alias PX-<ID>, no new global canon IDs).
usage: build_column.py CANON.md [ADDENDUM.md ...] > column.jsonl"""
import re,sys,json,hashlib,collections
ID=re.compile(r'(?<![A-Za-zА-Яа-я0-9_-])([A-Z][A-Z0-9]{0,11}(?:-[A-Z][A-Z0-9]{0,11}){0,3})-(\d{1,4})(?![0-9A-Za-z])(?:\s*(?:\.\.|…|–)\s*(?:\1-)?(\d{1,4})(?![0-9]))?')
PORT=re.compile(r':(8\d{3}|18\d{3})(?!\d)')
PATH=re.compile(r'\b((?:services|config|patches|state|organs|bin)/[\w./-]+\.(?:py|sh|yaml|yml|json))')
NOT_ID={'UTF','SHA','RFC','ISO','GPT','HTTP','QWEN','GLM','LFM'}
rank={'RANGE':0,'MENTION':1,'OWN':2}
recs={}
for f in sys.argv[1:]:
    sha=hashlib.sha256(open(f,'rb').read()).hexdigest()[:12]
    for n,raw in enumerate(open(f,encoding='utf-8'),1):
        l=raw.replace('\\','').replace('*','').replace('`','')
        ms=[m for m in ID.finditer(l) if m[1] not in NOT_ID]
        for m in ms:
            p,a,b=m.groups();lo=int(a);hi=int(b) if b and lo<int(b)<=lo+2000 else lo
            for k in range(lo,hi+1):
                i=f'{p}-{k:0{len(a)}d}'
                own=(k==lo and not b and re.match(r'^[\s|#>\-\d.\[(]*'+re.escape(i)+r'(?!\d)(?!\s*(\.\.|…))',l))
                d='OWN' if own else ('MENTION' if k in(lo,hi) else 'RANGE')
                r=recs.get((p,k))
                if r is None: r=recs[(p,k)]={'px':'PX-'+i,'id':i,'family':p,'def':d,'src':f'{sha}:{n}','ports':[],'paths':[]}
                elif rank[d]>rank[r['def']]: r.update({'def':d,'src':f'{sha}:{n}'})
                # bind evidence only from a line about this ID (own, or <=3 IDs on it)
                if d=='OWN' or (d=='MENTION' and len(ms)<=3):
                    r['ports']=sorted(set(r['ports'])|{int(x) for x in PORT.findall(l)})
                    r['paths']=sorted(set(r['paths'])|set(PATH.findall(l)))
for key in sorted(recs): print(json.dumps(recs[key],ensure_ascii=False))
