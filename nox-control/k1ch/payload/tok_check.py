import os,re,gzip,hashlib,base64,sys
H=os.path.dirname(os.path.abspath(__file__))
T=gzip.open(H+'/tokens.txt.gz','rt').read().split('\n')
skip={'models','node_modules','state','tmp','logs','channel','warm','build','dist','vendor','site-packages','__pycache__','.git','cache','hf','_deliver','backup','backups','staging_old'}
want=set(T);found=set();n=0
word=re.compile(r'[A-Za-z0-9_\-]+(?:\.[A-Za-z0-9]+)?')
api=[x for x in want if x.startswith('/')];apiset=set()
for R,D,F in os.walk('/workspace/nox'):
    D[:]=[d for d in D if d not in skip and not d.startswith(('venv','.','canon'))]
    for f in F:
        if f.startswith(('canon_v','ch_capability_gap','test_')) or not f.endswith(('.py','.js','.ts','.sh','.yaml','.yml','.html','.json','.conf')): continue
        if f.endswith('.json') and ('canon' in f or 'catalog' in f or 'registry' in f or 'capability' in f): continue
        p=os.path.join(R,f)
        try:
            if os.path.getsize(p)>600000: continue
            s=open(p,errors='ignore').read()
        except OSError: continue
        n+=1
        w=set()
        for x in word.findall(s):
            w.add(x); w.update(x.split('.'))
        w.add(f); found|=want&w
        for a in api:
            if a not in apiset and a in s: apiset.add(a)
found|=apiset
bits=bytearray((len(T)+7)//8)
for i,x in enumerate(T):
    if x in found: bits[i//8]|=1<<(i%8)
print('files=%d tokens=%d found=%d'%(n,len(T),len(found)))
print(base64.b64encode(bytes(bits)).decode())
