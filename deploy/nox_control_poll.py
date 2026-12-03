# Поллер управления: каждые 30с git pull, выполняет изменённые control/slotN.cmd, пишет отчёты
import os,subprocess,time,hashlib,glob,json
R="/workspace/nox"; CR=R+"/control_repo"; REPO="https://github.com/MSSTXNEWS/nox-helion-pp-private-build"; BR="ops-activate"
REP=R+"/control_reports"; os.makedirs(REP,exist_ok=True); os.makedirs(R+"/state",exist_ok=True)
def sh(c,cwd=None): return subprocess.run(["bash","-lc",c],capture_output=True,text=True,cwd=cwd,timeout=900).stdout.strip()
if not os.path.isdir(CR+"/.git"):
    sh("rm -rf %s; git clone --depth 1 -b %s %s %s"%(CR,BR,REPO,CR)); print("control_repo склонирован")
sh("git fetch --depth 1 origin %s && git reset --hard origin/%s"%(BR,BR),cwd=CR)
ST=R+"/state/control_hashes.json"; H=json.load(open(ST)) if os.path.exists(ST) else {}
for f in sorted(glob.glob(CR+"/control/slot*.cmd")):
    try: txt=open(f).read()
    except Exception: continue
    name=os.path.basename(f); h=hashlib.sha256(txt.encode()).hexdigest()[:16]
    if H.get(name)==h: continue
    H[name]=h
    print(time.strftime("%T"),"ВЫПОЛНЯЮ",name,flush=True)
    out=sh("cd %s && %s"%(R,txt))
    open(REP+"/"+name.replace(".cmd",".txt"),"w").write("# %s  %s\n$ %s\n\n%s\n"%(name,time.strftime("%F %T"),txt.strip()[:300],out[-6000:]))
json.dump(H,open(ST,"w"))
