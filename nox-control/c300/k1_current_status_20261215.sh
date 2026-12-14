#!/usr/bin/env bash
set -euo pipefail
exec python3 -I -B - <<'NOX_STATUS_PY'
import datetime, hashlib, json, os, re, shutil, socket, stat, subprocess, time, urllib.request, urllib.error
from pathlib import Path
HOST = "196be165daab"
BOOT = "be476d3b-8d66-42ec-ad1f-d5316694f7c5"
RID = "k1-status-20261215-four"
DEADLINE = datetime.datetime.fromisoformat("2026-12-15T04:00:00+00:00").timestamp()
r={"schema":"nox.k1.recovery-status.20261215.v1","request_id":RID,
"checked_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"status":"HOLD",
"native_mutations":False,"owner_rpc_attempted":False,"stop_changed":False,
"credentials_read":False,"acceptance_claimed":False}
def sha(s): return hashlib.sha256(s).hexdigest()
def metadata(path, maximum=None):
    try:
        s=os.lstat(path)
        v={"present":True,"type":"regular" if stat.S_ISREG(s.st_mode) else "directory" if stat.S_ISDIR(s.st_mode) else "other","size":s.st_size,"mode":oct(stat.S_IMODE(s.st_mode)),"uid":s.st_uid}
        if maximum is not None and stat.S_ISREG(s.st_mode) and s.st_size<=maximum:
            fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
            try:
                before=os.fstat(fd)
                raw=b""
                while len(raw)<=maximum:
                    c=os.read(fd,min(65536,maximum+1-len(raw)))
                    if not c: break
                    raw+=c
                after=os.fstat(fd)
                if len(raw)==before.st_size and before.st_mtime_ns==after.st_mtime_ns and before.st_ino==after.st_ino: v["sha256"]=sha(raw)
            finally: os.close(fd)
        return v
    except FileNotFoundError: return {"present":False}
    except Exception as e: return {"present":None,"error":type(e).__name__}
def health(port,path):
    try:
        with urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:%d%s"%(port,path),headers={"User-Agent":"NOX-K1-Recovery-Status/1"}),timeout=4) as x:
            return {"status":x.status}
    except urllib.error.HTTPError as e: return {"status":e.code}
    except Exception as e: return {"status":None,"error":type(e).__name__}
try:
    r["host"]=socket.gethostname()
    r["boot_id"]=Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    if not (os.getuid()==os.geteuid()==0 and r["host"]==HOST and time.time()<DEADLINE):
        r["reason"]="IDENTITY_OR_TTL_MISMATCH"
    else:
        flags=["/run/nox/STOP","/workspace/nox/STOP","/workspace/nox/STOP_ALL","/workspace/nox/state/STOP","/workspace/nox/state/STOP_ALL","/workspace/nox/state/NOX_STOP","/workspace/nox/state/owner_stop.active","/workspace/nox/state/task_admin.off","/workspace/nox/state/nox_subagents.off","/workspace/nox/state/agents.off"]
        r["boot_changed_since_20261214"]=r["boot_id"]!=BOOT
        r["stop_markers"]=[p for p in flags if os.path.lexists(p)]
        files=["/opt/nox-kombank-intake-v10e/scoped-v86-v1/activation.json","/opt/nox-kombank-intake-v10e/scoped-v86-v1/plan.json","/opt/nox-kombank-intake-v10e/scoped-v86-v1/policy.json","/opt/nox-kombank-intake-v10e/scoped-load22-v1/activation.json","/opt/nox-kombank-intake-v10e/scoped-load22-v1/plan.json","/opt/nox-kombank-intake-v10e/scoped-load22-v1/policy.json"]
        r["missing_scope_files"]={p:metadata(p,1048576) for p in files}
        r["review_key_public"]=metadata("/opt/nox-kombank-intake-v10e/reviewer-ed25519.pem")
        r["review_key_private"]=metadata("/var/lib/nox-review-v10e/ed25519.pem")
        r["accepted_bank"]=metadata("/var/lib/nox-kombank-v10e/accepted.sqlite3")
        supervisor = shutil.which("supervisorctl", path="/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin")
        p=subprocess.run([supervisor,"status"],capture_output=True,timeout=8,text=True,env={"PATH":"/usr/local/bin:/usr/bin:/bin","LANG":"C"}) if supervisor else subprocess.CompletedProcess(args=["supervisorctl"],returncode=127,stdout="",stderr="")
        r["supervisor_binary_found"]=supervisor is not None
        r["supervisor_exit"]=p.returncode
        services=[]
        for line in p.stdout.splitlines():
            match=re.match(r"^([a-zA-Z0-9_.-]{1,100})\s+(RUNNING|STOPPED|STARTING|FATAL|BACKOFF|EXITED|UNKNOWN)\b(.*)$",line)
            if match:
                name,status,detail=match.groups()
                item={"name":name,"status":status}
                if status=="RUNNING":
                    m=re.search(r"pid (\d+)",detail)
                    if m:item["pid"]=int(m.group(1))
                services.append(item)
        r["services"]=services
        r["running_services"]=sum(v["status"]=="RUNNING" for v in services)
        r["http"]={"body_8104":health(8104,"/health"),"web_8091":health(8091,"/health"),"bge_8105":health(8105,"/health")}
        count=0
        for pid in os.listdir("/proc"):
            if not pid.isdigit():continue
            try:
                data=Path("/proc",pid,"cmdline").read_bytes()[:4096]
                if b"nox_ops/worker.py" in data or b"nox_ops.worker" in data:count+=1
            except (OSError,ValueError):pass
        r["worker_process_count_matching_specific_code_path"]=count
        r["owner_identity"]=metadata("/workspace/nox/state/task_admin/owner.identity.json")
        r["status"]="OBSERVED"
except Exception as e:
    r["reason"]=type(e).__name__
print("NOX_K1_STATUS "+json.dumps(r,sort_keys=True,separators=(",",":"),ensure_ascii=True),flush=True)
NOX_STATUS_PY
