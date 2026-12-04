# slot33: сервер сам кладёт отчёт на Google Drive ВЛАДЕЛЬЦА (NOX_SERVER_REPORT.md/.json, маркер NOX_DRIVE_PIPE_OK.txt), цикл 30с.
# Только чтение существующих конфигов; ключи не создаются; ничего не удаляется; без туннелей.
cd /workspace/nox || exit 0
mkdir -p ops state
cat > ops/drive_sync.py <<'PY'
import os, sys, glob, json, re, time, subprocess, socket, shutil, configparser
R="/workspace/nox"; CR=R+"/control_reports"; ST=R+"/state/drive_sync.json"
MD="NOX_SERVER_REPORT.md"; JS="NOX_SERVER_REPORT.json"; PIPE="NOX_DRIVE_PIPE_OK.txt"
def sh(c, t=15):
    try:
        p=subprocess.run(c, shell=True, capture_output=True, text=True, timeout=t); return p.stdout+(p.stderr if p.returncode else "")
    except Exception as x: return "(ошибка: %s)"%x
def tail(p, n=40, w=3500):
    try: return "\n".join(open(p, errors="replace").read().splitlines()[-n:])[-w:]
    except Exception: return None
def newest(pats, k=3):
    fs=[]
    for p in pats: fs+=glob.glob(p, recursive=True)
    fs=[f for f in set(fs) if os.path.isfile(f)]
    return sorted(fs, key=os.path.getmtime, reverse=True)[:k]
def mt(f): return time.strftime("%m-%d %H:%M", time.gmtime(os.path.getmtime(f)))
def now(): return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

# ---------- ОБНАРУЖЕНИЕ ----------
def discover():
    info={"tools":{}, "candidates":[], "rejected":[]}
    for t in ("rclone","gdrive","gclone"): info["tools"][t]=shutil.which(t)
    info["env"]=sorted(k for k in os.environ if re.match(r"(RCLONE_|GDRIVE_|GOOGLE_APPLICATION_CREDENTIALS)", k))
    confs=[os.path.expanduser("~/.config/rclone/rclone.conf"), "/root/.config/rclone/rclone.conf", R+"/rclone.conf", R+"/.config/rclone/rclone.conf"]
    if info["tools"]["rclone"]:
        c=sh("rclone config file").strip().splitlines()
        if c and c[-1].startswith("/"): confs.insert(0, c[-1])
    info["rclone_conf_seen"]=[]
    for cf in dict.fromkeys(confs):
        if not os.path.isfile(cf): continue
        info["rclone_conf_seen"].append(cf)
        cp=configparser.RawConfigParser()
        try: cp.read(cf)
        except Exception: continue
        for s in cp.sections():
            if cp.get(s,"type",fallback="")!="drive": continue
            if cp.get(s,"service_account_file",fallback="") or cp.get(s,"service_account_credentials",fallback=""):
                info["rejected"].append({"method":"rclone:%s"%s,"why":"service-account: пишет в Drive сервис-аккаунта, не владельца"}); continue
            if cp.get(s,"team_drive",fallback=""):
                info["rejected"].append({"method":"rclone:%s"%s,"why":"shared/team drive, не личный Диск владельца"}); continue
            if not cp.get(s,"token",fallback=""):
                info["rejected"].append({"method":"rclone:%s"%s,"why":"нет oauth-токена"}); continue
            info["candidates"].append({"method":"rclone","remote":s,"conf":cf,"root":cp.get(s,"root_folder_id",fallback="")})
    for pat in ("~/.gdrive*","/root/.gdrive*",R+"/**/*service*account*.json",R+"/.gdrive*"):
        for f in glob.glob(os.path.expanduser(pat), recursive=True)[:5]:
            info["rejected"].append({"method":"file:"+f,"why":"найден файл, но автоматически не используется (проверить вручную: сервис-аккаунт != Диск владельца)"})
    return info

def rc(cand, *args, t=60):
    env=dict(os.environ, RCLONE_CONFIG=cand["conf"])
    try:
        p=subprocess.run(["rclone"]+list(args), capture_output=True, text=True, timeout=t, env=env); return p.returncode, (p.stdout+p.stderr)
    except Exception as x: return 1, str(x)

def upload(cand, local, name):
    return rc(cand, "copyto", local, "%s:%s"%(cand["remote"], name), *(["--drive-root-folder-id="+cand["root"]] if cand["root"] else []), t=90)

def fid(cand, name):
    c,o=rc(cand, "lsjson", "%s:"%cand["remote"], "--files-only", "--include", name, "--no-modtime", *(["--drive-root-folder-id="+cand["root"]] if cand["root"] else []), t=60)
    try: return [e.get("ID") for e in json.loads(o) if e.get("Name")==name]
    except Exception: return None

def pick(info):
    for c in info["candidates"]:
        who=rc(c, "about", "%s:"%c["remote"], "--json", t=40)
        c["about_rc"]=who[0]
        if who[0]==0: return c
        info["rejected"].append({"method":"rclone:"+c["remote"],"why":"about не прошёл: "+who[1][-200:]})
    return None

# ---------- ОТЧЁТ ----------
def build():
    sv=sh("supervisorctl status", 20); bad=[l for l in sv.splitlines() if "RUNNING" not in l]
    hj=sh("curl -s -m8 http://127.0.0.1:8790/health", 12)
    roles=[]
    try:
        def walk(o, pre=""):
            if isinstance(o, dict):
                for k,v in o.items():
                    if isinstance(v,(dict,list)): walk(v, pre+k+".")
                    else: roles.append("%s%s = %s"%(pre,k,v))
            elif isinstance(o, list):
                for i,v in enumerate(o[:30]): walk(v, pre+"%d."%i)
        walk(json.loads(hj)); roles=[r for r in roles if re.search(r"active|hold|role|advis|model|loaded|ready|status|ok", r, re.I)] or roles
    except Exception: roles=[hj.strip()[:1500] or "(нет ответа :8790)"]
    status={"time_utc":now(),"host":socket.gethostname(),"uptime":sh("uptime").strip(),
      "df_workspace":sh("df -h /workspace | tail -1").strip(),"df_shm":sh("df -h /dev/shm | tail -1").strip(),
      "nvidia":sh("nvidia-smi --query-gpu=name,memory.used,memory.total,utilization.gpu,temperature.gpu --format=csv,noheader").strip(),
      "supervisor_running":sv.count("RUNNING"),"supervisor_not_running":bad,"health_roles":roles[:60]}
    sec=[]
    sec.append(("1. СТАТУС","\n".join("%s: %s"%(k,v) for k,v in status.items())))
    body=[]
    for n in ["load_all_models","disk_cleanup","full_enable","megafix"]:
        t=tail("%s/%s.txt"%(CR,n),40) or tail("%s/logs/%s.txt"%(R,n),40)
        body.append("== %s.txt ==\n%s"%(n,t if t is not None else "(нет файла)"))
    sl=sorted(glob.glob(CR+"/slot*.txt"), key=os.path.getmtime, reverse=True)[:8]
    for f in sl: body.append("== %s (%s UTC) ==\n%s"%(os.path.basename(f),mt(f),tail(f,14,1200) or ""))
    sec.append(("2. ОТЧЁТЫ control_reports","\n\n".join(body)))
    nb=[]
    for d in sorted(glob.glob(R+"/state/selfwork/out/*"), key=os.path.getmtime, reverse=True)[:6]:
        nb.append("-- selfwork/out/%s (%s UTC) --"%(os.path.basename(d),mt(d)))
        for f in (newest([d+"/*.md",d+"/*.txt",d+"/*.json"],2) if os.path.isdir(d) else [d]):
            nb.append("[%s]\n%s"%(os.path.basename(f),tail(f,25,1500) or ""))
    for p in [R+"/state/selfwork/selfwork.log",R+"/logs/selfwork.out"]:
        t=tail(p,20,1800)
        if t: nb.append("== %s ==\n%s"%(p.replace(R+"/",""),t))
    t=tail(R+"/logs/razum.log",60,6000); nb.append("== logs/razum.log ==\n%s"%(t if t is not None else "(нет файла)"))
    for f in newest([R+"/logs/*chat*",R+"/logs/*cascade*",R+"/agent/out/*"],3):
        nb.append("== %s (%s UTC) ==\n%s"%(f.replace(R+"/",""),mt(f),tail(f,20,1800) or ""))
    sec.append(("3. ОТВЕТЫ/ЛОГИ НОКСА","\n\n".join(nb)))
    cb=[]
    for p in [R+"/state/night/probe_council.json",R+"/logs/fix_cascade_reliable.txt",R+"/logs/council_flags.txt",R+"/logs/fix_cascade.txt"]:
        t=tail(p,30,2500); cb.append("== %s ==\n%s"%(p.replace(R+"/",""),t if t is not None else "(нет)"))
    for f in newest([CR+"/*cascade*",CR+"/*council*",CR+"/*selftest*"],3):
        cb.append("== control_reports/%s (%s UTC) ==\n%s"%(os.path.basename(f),mt(f),tail(f,25,2000) or ""))
    sec.append(("4. САМОТЕСТ КАСКАДА","\n\n".join(cb)))
    md="# NOX SERVER REPORT\nобновлено: %s UTC, host=%s\n\n"%(now(),status["host"])+"\n\n".join("## %s\n```\n%s\n```"%(a,b) for a,b in sec)
    return md, {"status":status,"sections":{a:b[-6000:] for a,b in sec}}

def main(mode):
    info=discover(); cand=pick(info) if info["candidates"] else None
    os.makedirs(os.path.dirname(ST), exist_ok=True)
    res={"time":now(),"method":("rclone:%s"%cand["remote"]) if cand else None,"info":info}
    if not cand:
        res["error"]="Drive-доступ не найден"
        json.dump(res, open(ST,"w"), ensure_ascii=False, indent=1); return res
    md,js=build(); d="/tmp/nox_drive_up"; os.makedirs(d, exist_ok=True)
    open(d+"/"+MD,"w").write(md); json.dump(js, open(d+"/"+JS,"w"), ensure_ascii=False)
    out={}
    if mode=="init":
        open(d+"/"+PIPE,"w").write("PIPE_OK %s host=%s\n"%(now(),socket.gethostname()))
        out[PIPE]=upload(cand, d+"/"+PIPE, PIPE)
    out[MD]=upload(cand, d+"/"+MD, MD); out[JS]=upload(cand, d+"/"+JS, JS)
    res["upload_rc"]={k:v[0] for k,v in out.items()}; res["upload_err"]={k:v[1][-300:] for k,v in out.items() if v[0]}
    if mode=="init": res["ids"]={n:fid(cand,n) for n in (PIPE,MD,JS)}; res["about"]=rc(cand,"about","%s:"%cand["remote"],t=40)[1][:400]
    json.dump(res, open(ST,"w"), ensure_ascii=False, indent=1); return res

if __name__=="__main__":
    r=main(sys.argv[1] if len(sys.argv)>1 else "loop")
    if len(sys.argv)>1 and sys.argv[1]=="init": print(json.dumps(r, ensure_ascii=False, indent=1))
PY
cat > ops/drive_sync.sh <<'SH'
#!/bin/bash
while true; do timeout 120 python3 /workspace/nox/ops/drive_sync.py loop >/dev/null 2>&1; sleep 30; done
SH
chmod +x ops/drive_sync.sh
echo "=== slot33: Drive sync ==="
timeout 300 python3 ops/drive_sync.py init
if grep -q '"method": null' state/drive_sync.json 2>/dev/null || grep -q 'Drive-доступ не найден' state/drive_sync.json; then
  echo
  echo "Drive-доступ не найден. Цикл НЕ запущен."
  echo "Нужно владельцу: поставить rclone и добавить remote типа drive на ЛИЧНЫЙ Google-аккаунт владельца (rclone config -> drive, oauth, НЕ service account) в ~/.config/rclone/rclone.conf сервера; затем перезапустить слот (изменить файл slot33.cmd)."
else
  pkill -f drive_sync.sh 2>/dev/null; sleep 1
  nohup bash ops/drive_sync.sh >/dev/null 2>&1 &
  echo "цикл 30с запущен (ops/drive_sync.sh), состояние: state/drive_sync.json"
fi
