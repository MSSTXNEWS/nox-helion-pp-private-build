#!/usr/bin/env python3
"""NOX HELION v13.7 — STOP-aware, bounded gateway to EXISTING DL100.

No replacement downloader, scheduler, task queue, owner or model loader.
Stages missing catalog weights via the incumbent DL100 91-model source map.
Irreversible cleanup is delegated to the incumbent exact-SHA duplicate
cleaner. No bulk deletion of unique weights, S03, COMBANK or user data.

A successful launcher exit means ONLY dispatch. Real model SHA and runtime
acceptance require the separate native DL100 final receipt and model proofs.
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
OUTPUT=REPORTS/"NOX_V137_DL100_GUARDED.json"
SCHEMA="nox.native.dl100.guard.v13.7"
LAUNCH=CHECKOUT/"deploy/nox_dl100_launch.sh"
LOCK=STATE/"nox_v137_dl100_guard.lock"
STOP=("STOP","STOP_ALL","stop.active","stop_global","NOX_STOP","owner_stop.active")
PINS={
    "deploy/nox_dl100_launch.sh":"978240dda4948fe026b143f38b433ebf460c1763",
    "deploy/nox_dl100_exact_clean.py":"44dd46da17a1d1c35f4a27f04a9b978332d4bcb1",
    "deploy/nox_dl100_worker_v12.py":"5a359aefc35e1b3fd4cf25691636c9c6139fa676",
    "deploy/nox_k1_megafast_census_v12.py":"64f8a4af0849477a215b064edaca4dd02d936253",
    "deploy/load_all_models.sh":"5a8efbc9bf553770b180728bf92ee7a6539e3dc3",
    "deploy/load_all_models.py":"40fdea5678f154dea4cd13379e6f2308ecb1b566",
    "deploy/model_map.json":"f45b6bed31d3008762f4539ae68acc06b62f465f",
}
LIMIT_SECONDS=270

class Hold(RuntimeError):
    pass

def iso():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def active_stop(root=ROOT):
    s=root/"state"
    if s.is_symlink() or not s.is_dir():
        return ["STATE_UNKNOWN"]
    return [n for n in STOP if os.path.lexists(str(s/n))]

def atomic(p,x):
    if p.is_symlink() or p.parent.is_symlink() or not p.parent.is_dir():
        raise Hold("HOLD_REPORT_DIRECTORY")
    fd,temp=tempfile.mkstemp(prefix=".nox-v137-dl100-",dir=str(p.parent))
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(x,f,ensure_ascii=False,sort_keys=True,allow_nan=False)
            f.write("\n");f.flush();os.fsync(f.fileno())
        os.chmod(temp,0o600);os.replace(temp,p)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)

def readjson(p,cap=1_000_000):
    if p.is_symlink() or not p.is_file():
        raise Hold("HOLD_RECEIPT_PATH:"+p.name)
    fd=os.open(str(p),os.O_RDONLY|getattr(os,"O_NOFOLLOW",0))
    with os.fdopen(fd,"rb") as f:
        m=os.fstat(f.fileno())
        if not stat.S_ISREG(m.st_mode) or m.st_size>cap:
            raise Hold("HOLD_RECEIPT_SIZE:"+p.name)
        raw=f.read(cap+1)
    if len(raw)>cap:
        raise Hold("HOLD_RECEIPT_TOO_BIG:"+p.name)
    val=json.loads(raw)
    if type(val) is not dict:
        raise Hold("HOLD_RECEIPT_NOT_OBJECT:"+p.name)
    return val

def inventory():
    if ROOT.is_symlink() or CHECKOUT.is_symlink() or REPORTS.is_symlink():
        raise Hold("HOLD_K1_PATH_SYMLINK")
    if not (CHECKOUT/".git").is_dir():
        raise Hold("HOLD_K1_CHECKOUT")
    rows=json.loads((CHECKOUT/"deploy/model_map.json").read_bytes())
    if type(rows) is not list or len(rows)!=91:
        raise Hold("HOLD_91_MODEL_REGISTRY")
    if len({r.get("name") for r in rows if type(r) is dict})!=91:
        raise Hold("HOLD_MODEL_NAMES")
    return {"model_source_records":91,
            "tiers":{tier:sum(r.get("tier")==tier for r in rows) for tier in ("cpu","ram","vram")},
            "physical_weights_verified":"NOT_ATTESTED"}

def source_pins():
    if not (CHECKOUT/".git").is_dir():
        raise Hold("HOLD_NOT_A_GIT_CHECKOUT")
    for rel,expected in PINS.items():
        p=CHECKOUT/rel
        if p.is_symlink() or not p.is_file():
            raise Hold("HOLD_SOURCE_PATH:"+rel)
        try:
            head=subprocess.run(["git","-C",str(CHECKOUT),"rev-parse","--verify","HEAD:"+rel],
                                capture_output=True,text=True,timeout=10,stdin=subprocess.DEVNULL)
            work=subprocess.run(["git","-C",str(CHECKOUT),"hash-object","--no-filters",str(p)],
                                capture_output=True,text=True,timeout=10,stdin=subprocess.DEVNULL)
        except (OSError,subprocess.TimeoutExpired):
            raise Hold("HOLD_SOURCE_GIT_UNAVAILABLE")
        if head.returncode or work.returncode or head.stdout.strip()!=expected or work.stdout.strip()!=expected:
            raise Hold("HOLD_SOURCE_DRIFT:"+rel)
    return dict(PINS)

def lock_available(p):
    if p.is_symlink():
        raise Hold("HOLD_ACTIVE_LOCK_SYMLINK:"+p.name)
    fd=os.open(str(p),os.O_CREAT|os.O_RDWR|getattr(os,"O_NOFOLLOW",0),0o600)
    with os.fdopen(fd,"a+") as f:
        try:
            fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
            fcntl.flock(f,fcntl.LOCK_UN)
            return True
        except BlockingIOError:
            return False

def disk_ram():
    d=os.statvfs(str(ROOT))
    free=d.f_bavail*d.f_frsize/1e9
    values=[]
    c=Path("/sys/fs/cgroup")
    try:
        maxmem=(c/"memory.max").read_text().strip()
        if maxmem.isdigit():
            used=int((c/"memory.current").read_text().strip())
            values.append(max(0,(int(maxmem)-used)/1e9))
    except (OSError,ValueError):
        pass
    try:
        row=next(x for x in Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable:"))
        values.append(int(row.split()[1])*1024/1e9)
    except (OSError,ValueError,StopIteration,IndexError):
        pass
    return {"disk_free_gb":round(free,2),"ram_available_gb":round(min(values),2) if values else None}

def terminate_group(p):
    try:
        os.killpg(p.pid,signal.SIGTERM)
    except ProcessLookupError:
        pass
    try:
        p.communicate(timeout=8)
    except subprocess.TimeoutExpired:
        try:os.killpg(p.pid,signal.SIGKILL)
        except ProcessLookupError:pass
        p.communicate(timeout=5)

def run_existing_launcher():
    # Allow existing launcher only. Its child DL100 has its own persistent
    # native worker lock and a 30s STOP/disk/RAM watchdog.
    started=time.monotonic()
    p=subprocess.Popen(["bash",str(LAUNCH)],cwd=str(ROOT),stdin=subprocess.DEVNULL,
                       stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                       start_new_session=True)
    aborted=None
    buf=b""
    while True:
        try:
            output,_=p.communicate(timeout=1)
            buf=output[-160_000:]
            break
        except subprocess.TimeoutExpired:
            flags=active_stop()
            if flags:
                aborted="HOLD_STOP_DURING_LAUNCH:"+",".join(flags)
            elif time.monotonic()-started>LIMIT_SECONDS:
                aborted="HOLD_LAUNCH_TIMEOUT_POSSIBLE_EFFECT"
            if aborted:
                terminate_group(p)
                break
    return {"launcher_rc":p.returncode,"duration_s":round(time.monotonic()-started,1),
            "stdout_sha256":digest(buf),"stdout_bytes_captured":len(buf),
            "termination_reason":aborted}

def receipt_status(name):
    p=REPORTS/name
    try:
        data=readjson(p)
        return {"state":"READBACK_OBSERVED","age_s":round(time.time()-p.stat().st_mtime,1),
                "schema":str(data.get("schema",""))[:95],
                "status":str(data.get("status",data.get("state","UNKNOWN")))[:120]}
    except (OSError,ValueError,Hold,TypeError):
        return {"state":"MISSING_OR_UNTRUSTED_NO_ACCEPTANCE"}

def selftest():
    with tempfile.TemporaryDirectory() as d:
        r=Path(d);(r/"state").mkdir()
        assert active_stop(r)==[]
        (r/"state/STOP").touch()
        assert active_stop(r)==["STOP"]
        (r/"state/STOP").unlink()
        (r/"state/owner_stop.active").symlink_to("/nonexistent")
        assert active_stop(r)==["owner_stop.active"]
    assert len(PINS)==7 and LIMIT_SECONDS<900
    return {"schema":SCHEMA,"selftest":"PASS_STOP_SOURCE_GATES",
            "checks":5,"K1":"NOT_PROBED"}

def main():
    if len(sys.argv)==2 and sys.argv[1]=="--selftest":
        print(json.dumps(selftest(),sort_keys=True));return 0
    if len(sys.argv)!=2 or sys.argv[1]!="--apply":
        raise Hold("HOLD_EXPLICIT_APPLY_REQUIRED")
    if ROOT.is_symlink() or not ROOT.is_dir() or STATE.is_symlink() or not STATE.is_dir():
        raise Hold("HOLD_NATIVE_ROOT")
    if LOCK.is_symlink():
        raise Hold("HOLD_LOCK_SYMLINK")
    with LOCK.open("a+") as fd:
        try:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            raise Hold("HOLD_ALREADY_RUNNING")
        report={"schema":SCHEMA,"observed_at":iso(),"state":"HOLD",
                "model_downloads_verified":0,"deleted_unique_weights":False,
                "S03_modified":False,"queue_modified":False,
                "production_auto15_accepted":False}
        try:
            report["source"]=source_pins()
            report["registry"]=inventory()
            report["STOP"]=active_stop()
            if report["STOP"]:
                raise Hold("HOLD_STOP_BEFORE_LAUNCH")
            report["resources_before"]=disk_ram()
            # Existing DL100's exact duplicate cleaner runs BEFORE the stricter
            # 12GB download admission. This can unlock the resource cycle.
            for name in ("nox_dl100_worker.lock","download_all.lock",
                         "sequence.lock","cleanup_detail.lock"):
                if not lock_available(STATE/name):
                    raise Hold("HOLD_OTHER_DOWNLOAD_OWNER:"+name)
            report["execution"]=run_existing_launcher()
            report["resources_after"]=disk_ram()
            report["cleanup"]=receipt_status("nox_dl100_cleanup.json")
            report["launch"]=receipt_status("nox_dl100_launch.json")
            report["final"]=receipt_status("nox_dl100_final.json")
            if report["execution"]["termination_reason"]:
                report["state"]="HOLD_LAUNCH_UNKNOWN_EFFECT"
            elif report["execution"]["launcher_rc"]!=0:
                report["state"]="HOLD_DL100_LAUNCH_RC"
            else:
                report["state"]="NATIVE_DL100_LAUNCH_COMPLETED_NOT_MODEL_SHA_ATTESTED"
        except (Hold,OSError,ValueError,TypeError,subprocess.TimeoutExpired) as e:
            report["state"]="HOLD"
            report["reason"]=str(e) if isinstance(e,Hold) else type(e).__name__
        report["completed_at"]=iso()
        atomic(OUTPUT,report)
        print(json.dumps({"schema":SCHEMA,"state":report["state"],
                          "reason":report.get("reason"),
                          "download_receipt":str(OUTPUT),
                          "source_catalog":91,
                          "models_downloaded_and_sha_accepted":"NOT_ATTESTED",
                          "COMBANK_accepted":False},sort_keys=True))
        return 0 if report["state"]=="NATIVE_DL100_LAUNCH_COMPLETED_NOT_MODEL_SHA_ATTESTED" else 75

if __name__=="__main__":
    try:sys.exit(main())
    except (OSError,ValueError,Hold) as e:
        print(json.dumps({"schema":SCHEMA,"state":"HOLD",
                          "reason":str(e) if isinstance(e,Hold) else type(e).__name__}))
        sys.exit(75)
