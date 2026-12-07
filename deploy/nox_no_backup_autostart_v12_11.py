#!/usr/bin/env python3
"""K1 v12.11 owner-gated NOX service activation without model or S03 copies.
Reconciles the existing G0-G2 Supervisor graph. Never creates a second
queue, GPU owner or COMBANK, and never restarts the poller or host OS.
"""
from __future__ import annotations
import argparse, datetime as dt, hashlib, json, os, re, signal, stat
import subprocess, sys, tempfile
from pathlib import Path
ROOT=Path("/workspace/nox");STATE=ROOT/"state";DEPLOY=ROOT/"control_repo/deploy"
OUT=ROOT/"control_reports/NOX_AUTOSTART_V12_11.json"
BOOT=DEPLOY/"nox_k1_native_boot_v12.py"
AUTO=DEPLOY/"nox_auto15_native_megafleet_v12_8.py"
STOP=("STOP","STOP_ALL","stop.active","stop_global","NOX_STOP","owner_stop.active")
G0=("nox_autonomic_a_v12","nox_autonomic_b_v12","nox_autonomic_c_v12")
G1=("nox_control_poll","nox_channels","nox_selfmodel_v1","nox_queue_watch_v1")
G2=("nox_lymph","nox_global_ops_v12","nox_metacognition_v12")
class Hold(Exception):pass
def gate():
    if not STATE.is_dir() or STATE.is_symlink():raise Hold("HOLD_STATE_MISSING")
    if any((STATE/n).exists() for n in STOP):raise Hold("HOLD_ACTIVE_STOP")
    if ROOT.resolve()!=ROOT or not (ROOT/"control_repo/.git").is_dir():
        raise Hold("HOLD_K1_CHECKOUT")
def checksum(path):
    if not path.is_file() or path.is_symlink():raise Hold("HOLD_SOURCE_MISSING")
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    return h.hexdigest()
def run(args,timeout):
    try:
        p=subprocess.run(args,cwd=str(ROOT),input=b"",stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,timeout=timeout,check=False)
        return {"rc":p.returncode,"tail":p.stdout[-800:].decode("utf-8","replace"),"stdout":p.stdout[:100_000].decode("utf-8","replace")}
    except (OSError,subprocess.TimeoutExpired):
        return {"rc":125,"tail":"HOLD_EXECUTION_OR_TIMEOUT"}
def supervisor():
    p=run(["supervisorctl","status"],12)
    if p["rc"]!=0:raise Hold("HOLD_SUPERVISOR_UNAVAILABLE")
    services={}
    for line in p["stdout"].splitlines():
        bits=line.split()
        if len(bits)>=2:services[bits[0]]=bits[1]
    return services
def owner_binding():
    b=STATE/"nox_owner_auto15_binding.json"
    if not b.is_file() or b.is_symlink():return "HOLD_NO_OWNER_BINDING"
    try:
        v=json.loads(b.read_bytes())
        if v.get("schema")!="nox.owner-auto15-binding.v12" or v.get("approved") is not True:
            return "HOLD_UNAPPROVED_OWNER_BINDING"
        port=ROOT/"ops"/"nox_native_owner_port_v12.py"
        if checksum(port)!=v.get("owner_port_sha256"):return "HOLD_OWNER_PORT_SHA"
        return "OWNER_APPROVED"
    except (OSError,ValueError,TypeError,Hold):
        return "HOLD_OWNER_BINDING_INVALID"
def refresh_meta(before):
    name="nox_metacognition_v12"
    if before.get(name)!="RUNNING":return {"state":"HOLD_NOT_RUNNING"}
    p=Path("/etc/supervisor/conf.d")/(name+".conf")
    if not p.is_file() or p.is_symlink():return {"state":"HOLD_UNKNOWN_CONFIG"}
    try:
        src=p.read_text("utf-8")
        cmds=[line for line in src.splitlines() if line.startswith("command=")]
        if len(cmds)!=1 or "control_repo/deploy/nox_metacognition_v12.py" not in cmds[0] or "--serve" not in cmds[0]:
            return {"state":"HOLD_UNTRUSTED_COMMAND"}
    except (OSError,UnicodeError):return {"state":"HOLD_CONFIG_UNREADABLE"}
    gate()
    p=run(["supervisorctl","restart",name],32)
    after=supervisor().get(name)
    return {"state":"RESTARTED_STATUS_ONLY_NOT_E2E" if p["rc"]==0 and after=="RUNNING"
            else "HOLD_RESTART_FAILED","supervisor":after}
def save(report):
    if OUT.parent.is_symlink() or not OUT.parent.is_dir() or OUT.is_symlink():
        raise Hold("HOLD_REPORT_DIRECTORY")
    fd,temp=tempfile.mkstemp(prefix=".nox-autostart-",dir=str(OUT.parent))
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(report,f,ensure_ascii=False,sort_keys=True,allow_nan=False)
            f.write("\n");f.flush();os.fsync(f.fileno())
        os.chmod(temp,0o600);os.replace(temp,OUT)
    finally:
        if os.path.exists(temp):os.unlink(temp)
def apply():
    gate()
    report={"schema":"nox.autostart.v12.11","started":dt.datetime.now(dt.timezone.utc).isoformat(),
      "status":"HOLD","backup_created":False,"host_rebooted":False,
      "main_gpu_model_modified":False,"queue_modified":False,"s03_modified":False,
      "service_restarts":[]}
    states=supervisor()
    report["before"]={n:states.get(n,"UNKNOWN") for n in G0+G1+G2}
    gate()
    report["native_boot"]=run([sys.executable,"-I","-B",str(BOOT),"--once"],200)
    gate()
    states=supervisor()
    report["after_native_boot"]={n:states.get(n,"UNKNOWN") for n in G0+G1+G2}
    report["metacognition_refresh"]=refresh_meta(states)
    gate()
    status=owner_binding()
    report["owner_binding"]=status
    if status=="OWNER_APPROVED":
        report["auto15_install"]=run([sys.executable,"-I","-B",str(AUTO),"--install"],180)
    else:
        report["auto15_install"]={"rc":75,"state":status}
    gate()
    states=supervisor()
    report["after"]={n:states.get(n,"UNKNOWN") for n in G0+G1+G2}
    ready=all(states.get(n)=="RUNNING" for n in G0+G1+G2)
    report["status"]="CORE_G0_G2_SUPERVISOR_RUNNING_NOT_E2E_ATTESTED" if ready else "PARTIAL_HOLD_NATIVE_G0_G2"
    report["native_15_accepted"]=False
    report["completed"]=dt.datetime.now(dt.timezone.utc).isoformat()
    save(report)
    return report
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--apply",action="store_true",required=True)
    parser.parse_args()
    try:
        obj=apply();print(json.dumps(obj,ensure_ascii=False,sort_keys=True))
        return 0 if obj["status"].startswith("CORE_G0_G2_SUPERVISOR_RUNNING") else 75
    except (OSError,ValueError,TypeError,Hold) as e:
        obj={"schema":"nox.autostart.v12.11","status":"HOLD",
             "reason":str(e) if isinstance(e,Hold) else type(e).__name__}
        try:save(obj)
        except Exception:pass
        print(json.dumps(obj,ensure_ascii=False));return 75
if __name__=="__main__":sys.exit(main())
