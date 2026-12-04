# slot432: READ-ONLY аудит model_map: наличие файлов на диске/shm по записи (без изменений)
python3 -I - <<'PY'
import json,os,glob,fnmatch,re
R='/workspace/nox'
m=json.load(open(R+'/control_repo/deploy/model_map.json'))
env=open(R+'/state/nox_compute.env').read()
sk=set()
for mm in re.finditer(r'NOX_LOAD_SKIP="(?:\$\{NOX_LOAD_SKIP:-)?([^"}]*)',env):
    sk|={x for x in mm.group(1).split(',') if x}
def sz(d,inc):
    t=0;n=0
    for dp,_,fs in os.walk(d):
        for f in fs:
            p=os.path.join(dp,f)
            if inc and not any(fnmatch.fnmatch(f.lower(),i.lower()) or fnmatch.fnmatch(p.lower(),i.lower()) for i in inc.split(',')): continue
            try: t+=os.path.getsize(p);n+=1
            except: pass
    return t/1e9,n
print("NAME|ROLE|MAPGB|CLASS|SKIP|DISKGB|FILES|SHMGB|NOTE")
for e in m:
    d=os.path.join(R,e.get('path',''))
    g,n=sz(d,e.get('include')) if os.path.isdir(d) else (0,0)
    s,_=sz('/dev/shm/nox/'+e['name'],None) if os.path.isdir('/dev/shm/nox/'+e['name']) else (0,0)
    print("%s|%s|%s|%s|%s|%.2f|%d|%.2f|%s"%(e['name'],e.get('fn_role'),e.get('size_gb'),e.get('class'),'Y' if e['name'] in sk else '-',g,n,s,(e.get('note') or '')[:60].replace('|','/')))
print("SKIPLIST:",sorted(sk))
PY
