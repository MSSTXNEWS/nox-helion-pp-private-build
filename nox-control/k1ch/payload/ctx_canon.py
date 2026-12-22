#!/usr/bin/env python3
# Только чтение: где в коде K1 встречается каждый ID канона и что это за файл.
import os,re,gzip,sys,json
R='/workspace/nox'; H=os.path.dirname(os.path.abspath(__file__))
ids=set(gzip.open(H+'/canon_ids.txt.gz','rt').read().split('\n'))
rx=re.compile(r'(?<![\w-])(?:[A-ZА-Я][A-ZА-Я0-9]{0,11}(?:[-_][A-Z0-9_]{1,12}){0,3}-\d{1,4}|G\d{2}R?-\d{3})(?![\w])')
SKIP={'venv','.venv','node_modules','__pycache__','.git','vendor','models','weights','secrets','bonds','llama.cpp','site-packages','cache','logs'}
hits={}; imports=set(); files=0
for top in ('services','organs','agent','ops','bin','config','web/pkg','web/site/panel','tests'):
    for d,dn,fn in os.walk(os.path.join(R,top)):
        dn[:]=[x for x in dn if x not in SKIP]
        for f in fn:
            if not f.endswith(('.py','.sh','.js','.yaml','.yml','.json','.html','.toml','.conf')): continue
            p=os.path.join(d,f)
            try:
                if os.path.getsize(p)>1500000: continue
                t=open(p,errors='replace').read()
            except OSError: continue
            files+=1
            rel=p[len(R)+1:]
            if f.endswith(('.py','.sh','.conf')) and 'generated' not in rel: imports.update(re.findall(r'\bnox_[a-z0-9_]{4,}|\b[a-z]+_[a-z0-9_]{3,}(?=\b)',t))
            if 'organs/generated' in rel: k='G' if 'registry' not in f and 'manifest' not in f and 'index' not in f else 'R'
            elif '/tests' in '/'+rel or f.startswith('test_'): k='T'
            elif f.endswith(('.json','.yaml','.yml','.toml')): k='R'
            else: k='C'
            for i in set(rx.findall(t))&ids:
                e=hits.setdefault(i,{})
                if k not in e or (k=='C' and len(rel)<len(e[k])): e[k]=rel
paths=sorted({v for e in hits.values() for k,v in e.items() if k=='C'})
# вызывается ли предметный модуль где-то ещё
live={}
for p in paths:
    stem=os.path.splitext(os.path.basename(p))[0]
    live[p]=1 if stem in imports else 0
pi={p:n for n,p in enumerate(paths)}
rows=[]
for i in sorted(hits):
    e=hits[i]
    s=('C%d.%d'%(pi[e['C']],live[e['C']])) if 'C' in e else ''
    rows.append('%s\t%s%s%s%s'%(i,s,'G' if 'G' in e else '','T' if 'T' in e else '','R' if 'R' in e else ''))
part,n=int(sys.argv[1]),10
cache={}
for i in sorted(x for x in hits if 'C' in hits[x])[part::n]:
    p=hits[i]['C']
    if p not in cache: cache[p]=open(os.path.join(R,p),errors='replace').read().split('\n')
    L=cache[p]; occ=[k for k,l in enumerate(L) if i in l]
    if not occ: continue
    k=max(occ,key=lambda k:('def ' in L[k] or 'class ' in L[k], -k))
    ctx=' / '.join(x.strip()[:70] for x in L[k:k+3] if x.strip())
    print('%s\t%s:%d\tvyz=%d\tn=%d\t%s'%(i,p,k+1,live.get(p,0),len(occ),ctx[:170]))
