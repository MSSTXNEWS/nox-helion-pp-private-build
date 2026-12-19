import json,subprocess,os,re,sys,concurrent.futures as cf
N='/workspace/nox'; D=N+'/state/k1x_audit'; W=N+'/pkg_web'; PB=N+'/venv_pkg/bin'
miss=json.load(open(D+'/missing.json'))
def clean(n):
    n=re.sub(r'\[vendor[^\]]*\]','',n); n=re.sub(r'\(.*?\)','',n); return re.sub(r'\s+v?\d[\d.\-a-z]*$','',n.strip()).strip()
env=dict(os.environ,PATH=N+'/tools/node/bin:'+os.environ['PATH'])
def npm(it):
    id_,name,mg,ver,st,url,sha=it; spec=name+('@'+ver if ver else '')
    r=subprocess.run(['nice','-n','19','npm','pack',spec,'--silent','--pack-destination',W],capture_output=True,text=True,env=env,cwd=W,timeout=240)
    if r.returncode and ver: r=subprocess.run(['nice','-n','19','npm','pack',name,'--silent','--pack-destination',W],capture_output=True,text=True,env=env,cwd=W,timeout=240); spec=name+'@latest'
    f=(r.stdout.strip().splitlines() or [''])[-1]; h=''
    if f and os.path.exists(os.path.join(W,f)): h=subprocess.run(['sha256sum',os.path.join(W,f)],capture_output=True,text=True).stdout[:16]
    return [id_,'npm',spec,f,h,r.returncode,r.stderr[-80:].replace('\n',' ')]
def pip(it):
    id_,name,mg,ver,st,url,sha=it
    for spec in ([name+'=='+ver] if ver else [])+[name]:
        r=subprocess.run(['nice','-n','19',PB+'/pip','install','-q','--disable-pip-version-check','-c',N+'/state/k1x_dl/constraints.txt',spec],capture_output=True,text=True,timeout=600)
        if r.returncode==0: break
    return [id_,'pip',spec,'','',r.returncode,r.stderr[-80:].replace('\n',' ')]
items=[(i[0],clean(i[1]),i[2],i[3],i[4],i[5],i[6]) for i in miss]
npms=[i for i in items if i[2]=='npm' and i[4] in('НЕТ','ЗАГЛУШКА')]; pips=[i for i in items if i[2]=='pip']
res=[]
with cf.ThreadPoolExecutor(16) as ex: res+=list(ex.map(npm,npms))
for i in pips: res.append(pip(i))
with open(D+'/dlmiss_receipts.tsv','w') as f:
    for r in res: f.write('\t'.join(map(str,r))+'\n')
open(D+'/dlmiss_done','w').write('npm=%d ok=%d pip=%d ok=%d'%(len(npms),sum(1 for r in res if r[1]=='npm' and r[5]==0),len(pips),sum(1 for r in res if r[1]=='pip' and r[5]==0)))
