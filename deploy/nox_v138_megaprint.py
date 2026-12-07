#!/usr/bin/env python3
"""NOX HELION v13.8 ONE MEGAPRINT: incumbent services, AUTO15, cold policy,
exact-only cleanup, unique-state PC+disk backup, native physical readback.

No second scheduler/owner/queue. This is ONE DETACHED TRANSACTION started
by the EXISTING control poller, NOT perpetual ChatGPT background work.
The incumbent Supervisor keeps the AUTO15 processes alive (if installed).
Every stage is evidence-separated. A process, source CI or downloaded file
NEVER implies a COMBANK accepted task or S03 continuity.

No unconditional model downloads: legacy DL100 would redownload cold tiers!
All cold weights are removed only if independently pinned and not in use;
hot RAM and warm disk residency is audited but never forced past resources.
Future cold restore is handled by pinned v13.8 --restore MODEL.
"""
from __future__ import annotations

import datetime as dt
import fcntl
import hashlib
import json
import os
from pathlib import Path
import signal
import stat
import subprocess
import sys
import tempfile
import time

ROOT=Path("/workspace/nox")
CHECKOUT=ROOT/"control_repo"
STATE=ROOT/"state"
REPORTS=ROOT/"control_reports"
OUT=REPORTS/"NOX_V138_ONE_MEGAPRINT.json"
EVENTS=REPORTS/"NOX_V138_ONE_MEGAPRINT_EVENTS.jsonl"
LOG=REPORTS/"NOX_V138_ONE_MEGAPRINT.log"
INTENT=STATE/"nox_v138_one_megaprint_intent.json"
LOCK=STATE/"nox_v138_one_megaprint.lock"
SCHEMA="nox.native.one-megaprint.v13.8"
STOP=("STOP","STOP_ALL","stop.active","stop_global","NOX_STOP","owner_stop.active")
PINS={
 "deploy/nox_v138_weight_tiers.json":"701791a8856182b38c27cdaae9d89110bbd4dc0e",
 "deploy/nox_v138_cold_weight_lifecycle.py":"fefc43e3b32f033a20a05939f1b9bea3fc3df223",
 "deploy/nox_v138_unique_backup_pc_disk.py":"753d435d041aa511e5d8ed469e0e994a5569b519",
 "deploy/nox_v136_auto15_native_24x7.py":"18511bb6d3b0f5837a9412da2782e043b9ea5a17",
 "deploy/nox_v137_global_readback.py":"b04d38d75ffd15a4e5ed09004abcc32b81210051",
 "deploy/nox_k1_native_boot_v12.py":"57585ac6723bbf652f68a6769ebac64b697660ac",
 "deploy/nox_dl100_exact_clean.py":"44dd46da17a1d1c35f4a27f04a9b978332d4bcb1",
 "deploy/model_map.json":"f45b6bed31d3008762f4539ae68acc06b62f465f",
 "deploy/nox_auto15_native_megafleet_v12_8.py":"313f798177fdb3c98781ccf0f1487635f52f4282",
}
STAGES=(
 ("boot_existing_G0_G2","nox_k1_native_boot_v12.py","--once",300),
 ("auto15_supervisor","nox_v136_auto15_native_24x7.py","--install",290),
 ("exact_duplicate_cleanup","nox_dl100_exact_clean.py","--apply",215),
 ("cold_no_copies","nox_v138_cold_weight_lifecycle.py","--apply",705),
 ("unique_state_pc_and_disk","nox_v138_unique_backup_pc_disk.py","--apply",770),
 ("native_physical_readback","nox_v137_global_readback.py","--once",130)
)
class Hold(RuntimeError):pass
def utc():return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
def digest(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for x in iter(lambda:f.read(1<<20),b""):h.update(x)
    return h.hexdigest()
def stop_flags():
    return [s for s in STOP if os.path.lexists(str(STATE/s))]
def atomic(p,data):
    if p.is_symlink() or p.parent.is_symlink() or not p.parent.is_dir():
        raise Hold("HOLD_REPORT_DIRECTORY")
    fd,tmp=tempfile.mkstemp(prefix=".nox-v138-one-",dir=str(p.parent))
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(data,f,ensure_ascii=False,sort_keys=True,allow_nan=False)
            f.write("\n");f.flush();os.fsync(f.fileno())
        os.chmod(tmp,0o600);os.replace(tmp,p)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def event(data):
    if EVENTS.is_symlink():raise Hold("HOLD_EVENT_LOG_SYMLINK")
    with EVENTS.open("a",encoding="utf-8") as f:
        f.write(json.dumps(data,ensure_ascii=False,sort_keys=True,allow_nan=False)+"\n")
        f.flush();os.fsync(f.fileno())
def js(p):
    if p.is_symlink() or not p.is_file():return None
    if p.stat().st_size>5_000_000:return None
    try:
        data=json.loads(p.read_bytes())
        return data if type(data) is dict else None
    except (OSError,ValueError,TypeError):
        return None
def check_environment():
    for path in (ROOT,CHECKOUT,STATE,REPORTS):
        if path.is_symlink() or not path.is_dir():
            raise Hold("HOLD_NATIVE_ROOT:"+path.name)
    if not (CHECKOUT/".git").is_dir():
        raise Hold("HOLD_CONTROL_GIT")
    branch=subprocess.run(["git","-C",str(CHECKOUT),"symbolic-ref","--quiet","--short","HEAD"],
        capture_output=True,text=True,timeout=10)
    if branch.returncode or branch.stdout.strip()!="ops-activate":
        raise Hold("HOLD_CONTROL_BRANCH")
    for rel,expected in PINS.items():
        path=CHECKOUT/rel
        if path.is_symlink() or not path.is_file():
            raise Hold("HOLD_PINNED_FILE:"+rel)
        a=subprocess.run(["git","-C",str(CHECKOUT),"rev-parse","--verify","HEAD:"+rel],
            capture_output=True,text=True,timeout=10)
        b=subprocess.run(["git","-C",str(CHECKOUT),"hash-object","--no-filters",str(path)],
            capture_output=True,text=True,timeout=10)
        if a.returncode or b.returncode or a.stdout.strip()!=expected or b.stdout.strip()!=expected:
            raise Hold("HOLD_SOURCE_SHA:"+rel)
    if stop_flags():raise Hold("HOLD_ACTIVE_STOP")
    return {"branch":"ops-activate","sources_pinned":len(PINS),
            "self_sha256":digest(Path(__file__))}
def run_stage(name,source,mode,limit):
    if stop_flags():
        return {"stage":name,"status":"HOLD_STOP","reason":"STOP_ACTIVE"}
    cmd=[sys.executable,"-I","-B",str(CHECKOUT/"deploy"/source),mode]
    started=time.monotonic()
    p=None
    try:
        p=subprocess.Popen(cmd,cwd=str(ROOT),stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,stderr=subprocess.STDOUT,start_new_session=True)
        output,_=p.communicate(timeout=limit)
        return {"stage":name,"status":"RC0_NOT_NATIVE_ACCEPTANCE" if p.returncode==0 else "HOLD_NATIVE_RC",
                "rc":p.returncode,"duration_s":round(time.monotonic()-started,1),
                "output_sha256":hashlib.sha256(output).hexdigest(),
                "output_bytes":len(output)}
    except subprocess.TimeoutExpired:
        if p:
            try:os.killpg(p.pid,signal.SIGTERM)
            except ProcessLookupError:pass
            try:p.communicate(timeout=6)
            except subprocess.TimeoutExpired:
                try:os.killpg(p.pid,signal.SIGKILL)
                except ProcessLookupError:pass
                p.communicate(timeout=4)
        return {"stage":name,"status":"HOLD_TIMEOUT_PARTIAL_EFFECT_UNKNOWN"}
    except OSError:
        return {"stage":name,"status":"HOLD_STAGE_NOT_EXECUTABLE"}
def fresh_receipt(name,started_epoch):
    p=REPORTS/name
    if p.is_symlink() or not p.is_file():return None
    try:
        # A previous accepted receipt is not evidence that the present attempt
        # had any effect. Allow 2s filesystem timestamp tolerance only.
        if p.stat().st_mtime<started_epoch-2:return None
    except OSError:return None
    return js(p)

def disk():
    fs=os.statvfs(str(ROOT))
    return round(fs.f_bavail*fs.f_frsize/2**30,2)
def src_summary():
    names=json.loads((CHECKOUT/"deploy/model_map.json").read_bytes())
    policy=json.loads((CHECKOUT/"deploy/nox_v138_weight_tiers.json").read_bytes())
    if len(names)!=91:return {"state":"HOLD_MODEL_CATALOG"}
    return {"hot":len(policy["tiers"]["hot"]),"warm":len(policy["tiers"]["warm"]),
            "cold":len(policy["tiers"]["cold"]),"disk_gib_free":disk(),
            "weights_in_RAM":"NEEDS_NATIVE_RAM_RESIDENCY_READBACK",
            "cold_download_on_demand":"PINNED_RESTORE_AVAILABLE_NOT_E2E_TESTED"}
def status():
    obj=js(OUT)
    if obj is None:
        obj=js(INTENT)
        return {"schema":SCHEMA,"status":"NO_COMPLETED_NATIVE_RECEIPT",
                "intent":obj or "ABSENT"}
    return {"schema":SCHEMA,"status":obj.get("status"),"stages":obj.get("stages",[]),
            "disk_free_gib":obj.get("disk_free_gib"),
            "AUTO15":obj.get("AUTO15"),"PC_disk_backup":obj.get("PC_disk_backup"),
            "full_autonomy_attested":False}
def execute():
    if os.geteuid()!=0:raise Hold("HOLD_K1_NATIVE_ROOT_REQUIRED")
    check_environment()
    intent=js(INTENT)
    if not intent or intent.get("schema")!=SCHEMA:
        raise Hold("HOLD_ONEPRINT_INTENT_ABSENT")
    if LOCK.is_symlink():raise Hold("HOLD_TRANSACTION_LOCK_SYMLINK")
    with LOCK.open("a+") as lk:
        try:fcntl.flock(lk,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise Hold("HOLD_TRANSACTION_ALREADY_RUNNING")
        report={"schema":SCHEMA,"started_at":utc(),"status":"STARTED",
                "source":check_environment(),"stages":[],
                "models_downloaded":0,"cold_bytes_deleted":0,
                "backup_pc_sha_verified":False,"backup_disk_sha_verified":False,
                "physical_15_worker_pid_attested":False,
                "COMBANK_accepted_original_taskids":0,
                "S03_replay_attested":False,"full_autonomy_attested":False}
        atomic(OUT,report)
        epoch_by_stage={}
        for name,src,mode,timeout in STAGES:
            epoch_by_stage[name]=time.time()
            phase=run_stage(name,src,mode,timeout)
            report["stages"].append(phase)
            event({"time":utc(),**phase})
            report["last_stage"]=name
            atomic(OUT,report)
        cold=fresh_receipt("NOX_V138_COLD_WEIGHTS.json",epoch_by_stage["cold_no_copies"]) or {}
        pc=fresh_receipt("NOX_V138_UNIQUE_PC_DISK_BACKUP.json",epoch_by_stage["unique_state_pc_and_disk"]) or {}
        fleet=fresh_receipt("NOX_V136_AUTO15_NATIVE_24X7.json",epoch_by_stage["auto15_supervisor"]) or {}
        live=fresh_receipt("NOX_V137_K1_GLOBAL_READBACK.json",epoch_by_stage["native_physical_readback"]) or {}
        report["cold_bytes_deleted"]=cold.get("deleted_bytes",0)
        report["PC_disk_backup"]=pc.get("status","UNKNOWN")
        report["backup_pc_sha_verified"]=pc.get("pc_verified") is True
        report["backup_disk_sha_verified"]=pc.get("disk_verified") is True
        report["AUTO15"]=fleet.get("status","UNKNOWN")
        report["physical_15_worker_pid_attested"]=(
           live.get("status")=="FLEET_15_PHYSICAL_OBSERVED_NOT_PRODUCTION_ACCEPTED")
        report["model_tiers"]=src_summary()
        report["disk_free_gib"]=disk()
        report["blockers"]=[]
        if report["disk_free_gib"]<12:report["blockers"].append("HOLD_DISK_FLOOR_12GIB")
        if not report["physical_15_worker_pid_attested"]:report["blockers"].append("HOLD_15_PHYSICAL_WORKERS_NOT_ATTESTED")
        if not(report["backup_pc_sha_verified"] and report["backup_disk_sha_verified"]):
            report["blockers"].append("HOLD_PC_AND_K1_DISK_BACKUP_NOT_2_OF_2")
        if not any(d.get("state")=="DELETED_RESTORABLE_BY_PINNED_HF" for d in cold.get("details",[])):
            report["blockers"].append("COLD_PURGE_NO_VERIFIED_DELETE_RESULT")
        report["blockers"].extend("STAGE_"+v["stage"]+"_"+v["status"] for v in report["stages"]
                                  if v["status"]!="RC0_NOT_NATIVE_ACCEPTANCE")
        report["status"]=("PHYSICAL_15_AND_PC_BACKUP_VERIFIED_NOT_FULL_AUTONOMY"
            if report["physical_15_worker_pid_attested"]
            and report["backup_pc_sha_verified"] and report["backup_disk_sha_verified"]
            and report["disk_free_gib"]>=12 else "HOLD_PARTIAL_OR_UNKNOWN_NATIVE_EFFECTS")
        report["completed_at"]=utc()
        atomic(OUT,report)
        event({"time":utc(),"state":report["status"],"disk_gib_free":report["disk_free_gib"],
               "physical_15":report["physical_15_worker_pid_attested"],
               "pc_backup":report["backup_pc_sha_verified"],
               "disk_backup":report["backup_disk_sha_verified"]})
        return report["status"]
def launch():
    check_environment()
    if INTENT.is_symlink():raise Hold("HOLD_INTENT_SYMLINK")
    if INTENT.exists():
        print(json.dumps({"schema":SCHEMA,"status":"HOLD_PRIOR_INTENT_NO_BLIND_REPLAY",
            "existing":status()},ensure_ascii=False));return 75
    fd=os.open(str(INTENT),os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,"O_NOFOLLOW",0),0o600)
    with os.fdopen(fd,"w",encoding="utf-8") as f:
        json.dump({"schema":SCHEMA,"created_at":utc(),"source_sha":digest(Path(__file__)),
                   "status":"UNKNOWN_UNTIL_RUNTIME_RECEIPT"},f)
        f.write("\n");f.flush();os.fsync(f.fileno())
    # Detached one-shot native transaction, no second poller or scheduler.
    with LOG.open("a",encoding="utf-8") as log:
        proc=subprocess.Popen([sys.executable,"-I","-B",str(Path(__file__)),"--run"],
            cwd=str(ROOT),stdout=log,stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,start_new_session=True)
    print(json.dumps({"schema":SCHEMA,"status":"DISPATCHED_NOT_ATTESTED",
        "pid":proc.pid,"report":str(OUT),"events":str(EVENTS)},ensure_ascii=False))
    return 0
def selftest():
    assert len(STAGES)==6 and len(PINS)==9
    assert STAGES[0][0]=="boot_existing_G0_G2"
    assert STAGES[1][0]=="auto15_supervisor"
    assert STAGES[3][0]=="cold_no_copies"
    assert STAGES[4][0]=="unique_state_pc_and_disk"
    assert all(x[2] in ("--once","--install","--apply") for x in STAGES)
    return {"schema":SCHEMA,"selftest":"PASS_SOURCE_ONLY",
            "checks":6,"K1":"NOT_PROBED"}
def main():
    if len(sys.argv)==2 and sys.argv[1]=="--selftest":
        print(json.dumps(selftest(),sort_keys=True));return 0
    if len(sys.argv)!=2 or sys.argv[1] not in ("--launch","--run","--status"):
        raise Hold("HOLD_EXPLICIT_MODE")
    if sys.argv[1]=="--status":
        print(json.dumps(status(),ensure_ascii=False,sort_keys=True));return 0
    if sys.argv[1]=="--launch":return launch()
    status_code=execute()
    print(json.dumps({"schema":SCHEMA,"status":status_code,"report":str(OUT),
        "full_autonomy_attested":False},ensure_ascii=False))
    return 0 if status_code=="PHYSICAL_15_AND_PC_BACKUP_VERIFIED_NOT_FULL_AUTONOMY" else 75
if __name__=="__main__":
    try:sys.exit(main())
    except (Hold,OSError,TypeError,ValueError,subprocess.TimeoutExpired) as e:
        print(json.dumps({"schema":SCHEMA,"status":"HOLD",
             "reason":str(e) if isinstance(e,Hold) else type(e).__name__},ensure_ascii=False))
        sys.exit(75)
