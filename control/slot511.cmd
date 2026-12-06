#!/usr/bin/env bash
# NOX K1: print/install a bounded 15-AUTO admission inspector into the existing /ops.
# Source is non-secret; no model downloads, task forgery, restarts or new queue.
set -Eeuo pipefail
umask 077
ROOT=/workspace/nox
test -d "$ROOT/ops" && test -d "$ROOT/state" || { echo NOX15_HOLD=ROOT_UNKNOWN; exit 75; }
command -v python3 >/dev/null 2>&1 || { echo NOX15_HOLD=PYTHON_MISSING; exit 75; }
cat > "$ROOT/ops/nox_v12_15_capacity_preflight.py" <<'PY'
#!/usr/bin/env python3
"""NOX 15 universal AUTO: live, bounded, read-only preflight.

NOX queue/owner/CAS/STOP and COMBANK remain singular authoritative systems.
This script does NOT issue workers, edit trainer state, erase data, or download
models. Its purpose is to make the real blockers observable and to stop
unverified launches before consuming additional K1 RAM/VRAM.
"""
from __future__ import annotations
import datetime
import json
import os
from pathlib import Path
import re
import subprocess
import time
import urllib.error
import urllib.request

ROOT=Path("/workspace/nox")
GI=1024**3
AUTO=tuple("AUTO-%02d"%i for i in range(1,16))
DEDICATED=("CODER-01","CODER-02","CODER-03")
MAX_QUEUE_RESPONSE=64_000
RUN_LABEL="NOX-V12-15-ADMISSION-INSPECT"
SERVICES=("nox_control_poll","nox_channels","nox_bringup_watch",
          "nox_canonical_judge","nox_v12_continuity")
def j(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)
def cmd(args,timeout=4):
    try:
        proc=subprocess.run(args,capture_output=True,text=True,timeout=timeout,check=False)
        return proc.stdout[:30000] if proc.returncode==0 else None
    except (OSError,subprocess.TimeoutExpired):
        return None
def metrics():
    out={}
    fs=os.statvfs(str(ROOT))
    out["free_disk_gib"]=round(fs.f_bavail*fs.f_frsize/GI,3)
    out["free_disk_pct"]=round(100*fs.f_bavail/max(1,fs.f_blocks),2)
    try:
        lines=Path("/proc/meminfo").read_text()[:25000].splitlines()
        for line in lines:
            if line.startswith(("MemTotal:","MemAvailable:")):
                k,val=line.split(":")
                out[k.lower()+"_gib"]=round(int(val.strip().split()[0])*1024/GI,3)
    except (ValueError,OSError):pass
    cg=Path("/sys/fs/cgroup")
    try:
        mx=(cg/"memory.max").read_text().strip()
        cur=(cg/"memory.current").read_text().strip()
        if mx.isdigit() and cur.isdigit():
            out["cgroup_headroom_gib"]=round((int(mx)-int(cur))/GI,3)
            out["cgroup_headroom_pct"]=round(
                (int(mx)-int(cur))*100/max(1,int(mx)),2)
    except (OSError,ValueError):pass
    nvidia=cmd(["nvidia-smi","--query-gpu=memory.total,memory.free,utilization.gpu",
        "--format=csv,noheader,nounits"],timeout=5)
    if nvidia:
        try:
            values=nvidia.splitlines()[0].split(",")
            out["vram_total_gib"]=round(float(values[0].strip())/1024,3)
            out["vram_free_gib"]=round(float(values[1].strip())/1024,3)
            out["gpu_util_pct"]=float(values[2].strip())
        except (ValueError,IndexError):pass
    return out
def local_health(port,path):
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open("http://127.0.0.1:%d%s"%(port,path),timeout=2) as res:
            data=res.read(MAX_QUEUE_RESPONSE+1)
            if len(data)>MAX_QUEUE_RESPONSE:return {"http":res.status,"bounded":False}
            try:body=json.loads(data)
            except ValueError:return {"http":res.status,"schema":"UNKNOWN"}
            if not isinstance(body,dict):return {"http":res.status,"schema":"UNKNOWN"}
            return {"http":res.status,"keys":sorted(str(k)[:60] for k in body)[:32],
                    "counts":{k:body[k] for k in ("active","accepted","pending","count")
                              if k in body and type(body[k]) in (int,float)}}
    except urllib.error.HTTPError as error:
        return {"http":error.code}
    except (OSError,ValueError):
        return {"http":"UNREACHABLE"}
def supervisor():
    raw=cmd(["supervisorctl","status"],timeout=6)
    if raw is None:return {"known":False}
    states={}
    counts={}
    for line in raw.splitlines()[:1000]:
        found=re.match(r"^(\S{1,100})\s+(RUNNING|STOPPED|STARTING|BACKOFF|FATAL|EXITED|UNKNOWN)",line)
        if found:
            states[found[1]]=found[2]
            counts[found[2]]=counts.get(found[2],0)+1
    relevant={k:v for k,v in states.items()
              if (any(k==svc or k.startswith(svc+":") for svc in SERVICES)
                  or "self_impl" in k or "cascade" in k)}
    return {"known":True,"counts":counts,"relevant":dict(list(relevant.items())[:80]),
            "self_impl_running_processes":sum(
                1 for k,v in states.items() if "self_impl" in k and v=="RUNNING"),
            "total_service_records":len(states)}
def file_signals():
    roots=[ROOT/"control_repo"/"deploy",ROOT/"nox-control"/"selftools",ROOT/"ops"]
    wanted=("taskpacket.py","brain_supervisor.py","task_board.py",
            "nox_resource_broker_v12.py","nox_supercontext_memory_v12.py")
    found={}
    for name in wanted:
        candidates=[d/name for d in roots]
        found[name]=[str(p.relative_to(ROOT)) for p in candidates
                     if p.is_file() and not p.is_symlink()][:3]
    return found
def evaluate():
    m=metrics()
    sv=supervisor()
    brain=local_health(8790,"/health")
    queue=local_health(8790,"/canon/queue")
    chat=local_health(8091,"/api/health")
    reasons=[]
    if m["free_disk_gib"]<15 or m["free_disk_pct"]<10:
        reasons.append("DISK_BELOW_CANON_15G_OR_10PCT")
    if "cgroup_headroom_pct" not in m or m["cgroup_headroom_pct"]<15:
        reasons.append("CGROUP_MEMORY_RESERVE_BELOW_15PCT_OR_UNKNOWN")
    if "vram_total_gib" not in m or (
        m["vram_free_gib"]/max(0.01,m["vram_total_gib"])<0.10):
        reasons.append("GPU_VRAM_RESERVE_UNKNOWN_OR_BELOW_10PCT")
    if not sv["known"]:reasons.append("SUPERVISOR_UNAVAILABLE")
    elif any(x in ("FATAL","BACKOFF") for x in sv["relevant"].values()):
        reasons.append("INCUMBENT_SERVICES_UNHEALTHY")
    if brain.get("http")!=200:reasons.append("BRAIN_HEALTH_UNCONFIRMED")
    if queue.get("http")!=200:reasons.append("CANON_QUEUE_UNCONFIRMED")
    if chat.get("http")!=200:reasons.append("CHAT_HEALTH_UNCONFIRMED")
    # User choice means desired pool size, not actual resource reservation.
    reasons.append("FIFTEEN_REAL_OWNER_CAS_COMBANK_CLAIMS_NOT_PROVEN")
    report={"schema":"nox.v12.15-auto-preflight","generated_at_utc":
            datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "requested_auto_capacity":15,"actual_auto_accepted":"NOT_MEASURED",
        "dedicated_coders_separate":list(DEDICATED),
        "one_existing_queue_only":True,"resource_metrics":m,
        "supervisor":sv,"health":{"brain":brain,"canon_queue":queue,"chat":chat},
        "expected_native_contract_files":file_signals(),"hold_reasons":sorted(set(reasons)),
        "new_queue_created":False,"services_started":0,"models_downloaded":0,
        "full_auto_activation":"HOLD","proof":"K1-only-if-poller-reports-execution"}
    return report
def write_atomically(path,text):
    import tempfile
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix=".nox15-",dir=str(path.parent))
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as file:
            file.write(text)
            file.flush()
            os.fsync(file.fileno())
        os.chmod(tmp,0o600)
        os.replace(tmp,str(path))
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def main():
    report=evaluate()
    output=j(report)+"\n"
    write_atomically(ROOT/"state"/"nox_v12_15_preflight.json",output)
    write_atomically(ROOT/"control_reports"/"nox_v12_15_preflight.json",output)
    print("NOX15_SERVER_CODE=INSTALLED")
    print("NOX15_RESOURCE_HEADROOM="+j(report["resource_metrics"]))
    print("NOX15_SUPERVISOR_SUMMARY="+j(report["supervisor"].get("counts",{})))
    print("NOX15_QUEUE_HEALTH="+j(report["health"]["canon_queue"]))
    print("NOX15_REQUESTED=15 ACTUAL_ACCEPTED=UNVERIFIED")
    print("NOX15_HOLDS="+j(report["hold_reasons"]))
    print("NOX15_DIAGNOSTIC_REPORT=/workspace/nox/control_reports/nox_v12_15_preflight.json")
if __name__=="__main__":main()
PY
chmod 700 "$ROOT/ops/nox_v12_15_capacity_preflight.py"
python3 -B "$ROOT/ops/nox_v12_15_capacity_preflight.py"
echo NOX15_SLOT511=ONE_SHOT_SERVER_INSPECTION_COMPLETE_NO_FAKE_ACTIVATION
