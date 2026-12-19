import json,os,re,sys,subprocess,hashlib,time,urllib.request,urllib.parse,shutil
N='/workspace/nox'; S=N+'/state/k1l'; os.makedirs(S,exist_ok=True)
REC=S+'/receipts.tsv'
def get(u):
    return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'k1l'}),timeout=40))
def rec(*a): open(REC,'a').write('\t'.join(str(x) for x in a)+'\n')
def free(): return shutil.disk_usage(N).free/2**30
def resolve(c):
    if c.startswith('search:'):
        q,key=c[7:].split('|')
        try:
            r=get('https://huggingface.co/api/models?sort=downloads&limit=15&search='+urllib.parse.quote(q))
        except Exception as e: return None
        for m in r:
            if re.search(key,m['id'],re.I): return m['id']
        return None
    return c
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1<<24),b''): h.update(b)
    return h.hexdigest()
def run(job):
    name,cands,pat,maxg,dest=job; dest=N+'/models/'+dest; os.makedirs(dest,exist_ok=True)
    for c in cands:
        repo=resolve(c)
        if not repo: continue
        try: m=get(f'https://huggingface.co/api/models/{repo}?blobs=true')
        except Exception as e: rec(name,repo,'API_FAIL',str(e)[:60]); continue
        lic=(m.get('cardData') or {}).get('license'); gated=m.get('gated')
        if gated: rec(name,repo,'HOLD_GATED',lic); return
        if lic and re.search(r'(?i)nc|cc-by-nc|research|agpl|gpl',str(lic)): rec(name,repo,'HOLD_LICENSE',lic); return
        fs=[s for s in m.get('siblings',[]) if re.search(pat,s['rfilename'])]
        if not fs: rec(name,repo,'NO_FILE',lic); continue
        tot=sum((s.get('size') or 0) for s in fs)/2**30
        if tot>maxg: # take smallest single weight file set
            fs.sort(key=lambda s:s.get('size') or 0); fs=fs[:1]; tot=(fs[0].get('size') or 0)/2**30
        if free()-tot<30: rec(name,repo,'SKIP_DISK',f'free={free():.1f} need={tot:.1f}'); return
        ok_all=True
        for s in fs:
            out=os.path.join(dest,s['rfilename']); os.makedirs(os.path.dirname(out),exist_ok=True)
            t=time.time(); rc=subprocess.call(['nice','-n','19','ionice','-c3','curl','-sfL','--retry','5','-C','-','-o',out,f'https://huggingface.co/{repo}/resolve/main/'+urllib.parse.quote(s['rfilename'])])
            want=(s.get('lfs') or {}).get('sha256'); h=sha(out) if os.path.exists(out) else ''
            ok=rc==0 and (want is None or h==want); ok_all&=ok
            rec(name,repo,s['rfilename'],lic,f"{(s.get('size') or 0)/2**20:.0f}MB",f'rc={rc}',f'sha_ok={ok}',h,f'{int(time.time()-t)}s',dest)
        return
    rec(name,'-','UNRESOLVED','')
JOBS=json.load(open(sys.argv[1]))
for j in JOBS: 
    try: run(j)
    except Exception as e: rec(j[0],'-','EXC',str(e)[:100])
open(S+'/done_'+os.path.basename(sys.argv[1]),'w').write('done')
