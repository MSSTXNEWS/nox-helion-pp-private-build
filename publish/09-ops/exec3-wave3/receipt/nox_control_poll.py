# Поллер управления (v2, устойчивый): каждый проход git pull, выполняет изменённые control/slotN.cmd, пишет отчёты.
# Фиксы v2: (1) курсор хешей сохраняется ДО запуска слота и после каждого (слот не зацикливается);
# (2) слот идёт в своей process-group, вывод в файл (фоновые дети не вешают pipe), жёсткий таймаут -> killpg;
# (3) любое исключение логируется, поллер идёт к следующему слоту; (4) слот, начатый >=2 раз и не завершённый — пропускается;
# (6) v3: heartbeat state/poller.hb + flock state/poller.lock (канал №1 демона nox_channels). (5) --skip name1,name2 — пометить слоты выполненными без запуска (одноразовый пинок). Env NOX_SLOT_TIMEOUT (по умолч. 900).
import os,subprocess,time,hashlib,glob,json,signal,sys,traceback
R="/workspace/nox"; CR=R+"/control_repo"; REPO="https://github.com/MSSTXNEWS/nox-helion-pp-private-build"; BR="ops-activate"
REP=R+"/control_reports"; os.makedirs(REP,exist_ok=True); os.makedirs(R+"/state",exist_ok=True)
TMO=int(os.environ.get("NOX_SLOT_TIMEOUT","900"))
ST=R+"/state/control_hashes.json"; INF=R+"/state/control_inflight.json"; LOG=REP+"/poller.log"
HB=R+"/state/poller.hb"
def hb():
    try: open(HB,"w").write(str(int(time.time())))
    except Exception: pass
def log(m):
    hb(); s="%s %s"%(time.strftime("%F %T"),m); print(s,flush=True)
    try: open(LOG,"a").write(s+"\n")
    except Exception: pass
def jload(p):
    try: return json.load(open(p))
    except Exception: return {}
def jsave(p,d):
    try:
        t=p+".tmp"; json.dump(d,open(t,"w")); os.replace(t,p)
    except Exception as e: log("save fail %s: %s"%(p,e))
def run(cmd,cwd=None,t=TMO,outf=None):
    """bash -lc в своей группе; вывод в файл; по таймауту убивает всю группу. -> (rc|'TIMEOUT'|'ERR', вывод)"""
    of=outf or (R+"/state/.poll_out_%d"%os.getpid())
    try:
        with open(of,"w") as fo:
            p=subprocess.Popen(["bash","-lc",cmd],stdout=fo,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,cwd=cwd,start_new_session=True)
            try: rc=p.wait(timeout=t)
            except subprocess.TimeoutExpired:
                try: os.killpg(p.pid,signal.SIGKILL)
                except Exception: pass
                try: p.wait(timeout=10)
                except Exception: pass
                rc="TIMEOUT"
    except Exception as e:
        return "ERR","%s"%e
    try: out=open(of,errors="replace").read()
    except Exception: out=""
    return rc,out
def receipt_header(name, rc, started_at, completed_at):
    """Preserve the legacy first line; independently mark its timezone."""
    iso=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(completed_at))
    legacy=iso[:-1].replace("T", " ")
    return "# %s  %s  rc=%s (%.0fс)\n# nox-receipt-time %s\n"%(name,legacy,rc,max(0,completed_at-started_at),iso)

def main():
    H=jload(ST); I=jload(INF)
    if not os.path.exists(INF):                           # первый запуск v2: slot23 (длинный) зациклил v1 — помечаем выполненным
        sys.argv.append("--skip=slot23.cmd"); jsave(INF,{})
    for a in sys.argv[1:]:
        if a.startswith("--skip"):
            names=(a.split("=",1)[1] if "=" in a else "").split(",")
            for n in [x for x in names if x]:
                f=CR+"/control/"+n
                try: H[n]=hashlib.sha256(open(f).read().encode()).hexdigest()[:16]; log("skip-mark %s"%n)
                except Exception as e: log("skip %s: %s"%(n,e))
            jsave(ST,H)
    if not os.path.isdir(CR+"/.git"):
        run("rm -rf %s; git clone --depth 1 -b %s %s %s"%(CR,BR,REPO,CR),t=300); log("control_repo склонирован")
    rc,o=run("git fetch --depth 1 origin %s && git reset --hard origin/%s"%(BR,BR),cwd=CR,t=120)
    if rc!=0: log("git sync rc=%s %s"%(rc,o[-200:]))
    for f in sorted(glob.glob(CR+"/control/slot*.cmd"),key=lambda x:[int(c) if c.isdigit() else c for c in __import__("re").split(r"(\d+)",x)]):
        try:
            try: txt=open(f).read()
            except Exception: continue
            name=os.path.basename(f); h=hashlib.sha256(txt.encode()).hexdigest()[:16]
            if H.get(name)==h: continue
            key=name+":"+h; n=I.get(key,0)
            H[name]=h; jsave(ST,H)                       # курсор ДО запуска: не зациклимся
            rp=REP+"/"+name.replace(".cmd",".txt")
            if n>=2:
                log("ПРОПУСК %s (начат %d раз без завершения)"%(name,n))
                open(rp,"w").write("# %s ПРОПУЩЕН поллером: зависал/падал %d раз\n"%(name,n)); continue
            I[key]=n+1; jsave(INF,I)
            log("ВЫПОЛНЯЮ %s (таймаут %ds)"%(name,TMO))
            t0=time.time(); rc,out=run("cd %s && %s"%(R,txt),t=TMO); completed_at=time.time()
            I.pop(key,None); jsave(INF,I)
            log("%s rc=%s %.0fс"%(name,rc,max(0,completed_at-t0)))
            open(rp,"w").write(receipt_header(name,rc,t0,completed_at)+"$ %s\n\n%s\n"%(txt.strip()[:300],out[-6000:]))
        except Exception:
            log("ОШИБКА слота %s: %s"%(f,traceback.format_exc()[-400:]))
    jsave(ST,H)
def single():
    """один проход одновременно (flock); второй экземпляр тихо выходит"""
    try:
        import fcntl; f=open(R+"/state/poller.lock","w"); fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB); return f
    except Exception as e:
        if "BlockingIOError" in repr(e) or getattr(e,"errno",0) in (11,35): return None
        return True
_L=single()
if _L is None: sys.exit(0)
hb()
try: main()
except Exception: log("FATAL "+traceback.format_exc()[-500:])
