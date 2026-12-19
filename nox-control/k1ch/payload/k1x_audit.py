import csv,os,re,subprocess,json,glob,sys,time
N='/workspace/nox'; P='/workspace/nox/state/lanes_repo/nox-control/k1ch/payload/'
def sh(c,t=60):
    try: return subprocess.run(c,shell=True,capture_output=True,text=True,timeout=t).stdout
    except Exception: return ''
norm=lambda s: re.sub(r'[^a-z0-9]','',s.lower())
def vt(v):
    return tuple(int(x) for x in re.findall(r'\d+',v or '')[:4])
# корпуса
pipv={}; 
for env,tag in ((N+'/venv_pkg/bin/pip','pkg'),(N+'/venv/bin/pip','live'),(N+'/venv_k1x_st/bin/pip','st'),(N+'/venv_k1x_garak/bin/pip','garak')):
    for l in sh(env+' list --format=freeze 2>/dev/null',90).splitlines():
        if '==' in l: n,v=l.split('==',1); pipv.setdefault(norm(n),{})[tag]=v
npmv={}
for f in glob.glob(N+'/pkg_web/*.tgz')+glob.glob(N+'/pkg/*/*.tgz')+glob.glob(N+'/pkg_installed/*/*.tgz'):
    b=os.path.basename(f)[:-4]; m=re.match(r'(.+?)-(\d[\w.\-]*)$',b)
    if m: npmv.setdefault(norm(m.group(1)),set()).add(m.group(2))
vend=set(); 
for d in (N+'/webserve/vendor',N+'/web/vendor',N+'/site/vendor',N+'/vendor',N+'/pkg_installed'):
    if os.path.isdir(d):
        for n in os.listdir(d): vend.add(norm(re.sub(r'@[\d.]+.*$','',n)))
files=[]  # (path,size)
for d,dep in ((N+'/bin',2),(N+'/models',5),(N+'/pkg',3),(N+'/tools',2),(N+'/build',2),(N+'/build_k1x',2),(N+'/src',2),(N+'/ops',2),(N+'/organs',2),(N+'/features',2)):
    for l in sh("find %s -maxdepth %d \\( -type f -o -type d \\) -printf '%%s %%p\\n' 2>/dev/null | head -60000"%(d,dep),60).splitlines():
        try: s,p=l.split(' ',1); files.append((int(s),p))
        except: pass
fl=[(s,p,p.lower()) for s,p in files]
sup=sh('cat /etc/supervisor/conf.d/*.conf 2>/dev/null').lower()+sh('cat %s/swap/*.yaml %s/config/llama-swap-canon-v6.yaml 2>/dev/null'%(N,N)).lower()
rows=list(csv.DictReader(open(P+'k1x_catalog293.csv',encoding='utf-8')))
def clean(n):
    n=re.sub(r'\[vendor[^\]]*\]','',n); n=re.sub(r'\(.*?\)','',n); n=re.sub(r'\s+v?\d[\d.\-a-z]*$','',n.strip()); return n.strip()
out=[]
for r in rows:
    name=clean(r['название']); mg=r['менеджер']; want=r['версия_актуальная'] or r['версия']
    nm=norm(name.split('/')[-1] if name.startswith('@') else name); nm_full=norm(name)
    st='НЕТ'; ev=''; integ='НЕ_ИНТЕГРИРОВАНО'
    keys={nm,nm_full}|{norm(w) for w in re.split(r'[\s/,+]+',name) if len(w)>=5}
    hit=False
    for k in keys:
        if k in pipv:
            v=pipv[k]; have=next(iter(v.values())); hit=True
            st='ВЕРСИЯ_НИЖЕ_КАНОНА' if want and vt(have)<vt(want) else 'СКАЧАНО_ЕСТЬ'; ev='pip %s'%v
            if 'live' in v: integ='ИНТЕГРИРОВАНО(live venv)'
            break
        kk=k if k in npmv else next((x for x in npmv if len(k)>=5 and x.endswith(k)),None)
        if kk:
            k=kk; v=npmv[k]; hit=True; st='СКАЧАНО_ЕСТЬ' if (not want or want in v) else 'ВЕРСИЯ_НИЖЕ_КАНОНА'; ev='npm tgz %s'%sorted(v)
            if k in vend: integ='ИНТЕГРИРОВАНО(vendor)'
            break
        if k in vend: hit=True; st='СКАЧАНО_ЕСТЬ'; ev='vendor dir'; integ='ИНТЕГРИРОВАНО(vendor)'; break
    if not hit:
        ks=[k for k in keys if len(k)>=5]
        m=[(s,p) for s,p,pl in fl if any(k in norm(pl.split('/')[-1]) for k in ks)]
        if m:
            big=[x for x in m if x[0]>1048576]; hit=True
            if big: st='СКАЧАНО_ЕСТЬ'; ev='file %s %dMB'%(big[0][1][-70:],big[0][0]//1048576)
            elif any(x[0]>1024 for x in m): st='ЗАГЛУШКА' if any(w in r['название'].lower() for w in ('gguf','weights','модель','model')) or '/models/' in m[0][1] else 'СКАЧАНО_ЕСТЬ'; ev='file %s %dKB'%(m[0][1][-70:],m[0][0]//1024)
            else: st='СКАЧАНО_ЕСТЬ' if os.path.isdir(m[0][1]) else 'ЗАГЛУШКА'; ev='%s'%m[0][1][-70:]
            if any(k in sup for k in ks): integ='ИНТЕГРИРОВАНО(supervisor/swap)'
    if not hit and any(len(k)>=6 and k in norm(sup) for k in keys): st='СКАЧАНО_ЕСТЬ'; ev='supervisor/swap'; integ='ИНТЕГРИРОВАНО(supervisor/swap)'
    out.append([r['id'],r['блок'][:24],name[:60],mg,want,r['лицензия_первоисточник'],r['статус_v2'],st,integ,ev,r['url_артефакта'][:120],r['sha_первоисточника'][:40]])
D=N+'/state/k1x_audit'; os.makedirs(D,exist_ok=True)
with open(D+'/audit_300.csv','w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f); w.writerow(['id','блок','название','менеджер','версия_канона','лицензия','статус_каталога_v2','НАЛИЧИЕ_K1','ИНТЕГРАЦИЯ','доказательство','url','sha']); w.writerows(out)
import collections
c=collections.Counter(o[7] for o in out); ci=collections.Counter(o[8].split('(')[0] for o in out)
print('ВСЕГО',len(out),dict(c),dict(ci))
miss=[o for o in out if o[7] in('НЕТ','ЗАГЛУШКА','ВЕРСИЯ_НИЖЕ_КАНОНА')]
cm=collections.Counter((o[3] or 'none',o[7]) for o in miss); print(dict(cm))
json.dump([[o[0],o[2],o[3],o[4],o[7],o[10],o[11]] for o in miss],open(D+'/missing.json','w'),ensure_ascii=False)
