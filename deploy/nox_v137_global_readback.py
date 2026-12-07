#!/usr/bin/env python3
"""NOX HELION v13.7 — read-only physical K1 reconciliation for AUTO15 + models.

Uses actual filesystem census, Supervisor worker process/heartbeat monitor,
DL100 native receipts and checks model registry. NEVER claims model SHA,
COMBANK acceptance, owner approval, host boot persistence or full autonomy
based on merely existing files or physical worker PIDs.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import time

ROOT=Path("/workspace/nox")
REPO=ROOT/"control_repo"
REPORTS=ROOT/"control_reports"
OUT=REPORTS/"NOX_V137_K1_GLOBAL_READBACK.json"
SCHEMA="nox.native.global-readback.v13.7"
MODEL_MAP=REPO/"deploy/model_map.json"
FLEET=REPO/"deploy/nox_auto15_native_megafleet_v12_8.py"
STOP=("STOP","STOP_ALL","stop.active","stop_global","NOX_STOP","owner_stop.active")
WEIGHT_EXT=(".gguf",".safetensors",".onnx",".bin",".pt",".pth")
RECEIPTS={
    "auto15":"NOX_V136_AUTO15_NATIVE_24X7.json",
    "auto15_native_boot":"nox_auto15_native_megaboot_v12_8.json",
    "dl100_guard":"NOX_V137_DL100_GUARDED.json",
    "dl100_launch":"nox_dl100_launch.json",
    "dl100_final":"nox_dl100_final.json",
    "dl100_exact_cleanup":"nox_dl100_cleanup.json",
}

class Hold(RuntimeError):
    pass

def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")

def read(path,cap=3_000_000):
    if path.is_symlink() or not path.is_file():
        raise Hold("HOLD_PATH:"+path.name)
    fd=os.open(str(path),os.O_RDONLY|getattr(os,"O_NOFOLLOW",0))
    with os.fdopen(fd,"rb") as f:
        m=os.fstat(f.fileno())
        if not stat.S_ISREG(m.st_mode) or m.st_size>cap:
            raise Hold("HOLD_FILE_SIZE_OR_TYPE:"+path.name)
        data=f.read(cap+1)
    if len(data)>cap:
        raise Hold("HOLD_FILE_CAP:"+path.name)
    return data

def jsonfile(path,cap=3_000_000):
    return json.loads(read(path,cap))

def atomic(path,obj):
    if path.is_symlink() or path.parent.is_symlink() or not path.parent.is_dir():
        raise Hold("HOLD_REPORT_DIRECTORY")
    fd,temp=tempfile.mkstemp(prefix=".nox-v137-global-",dir=str(path.parent))
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(obj,f,ensure_ascii=False,sort_keys=True,allow_nan=False)
            f.write("\n");f.flush();os.fsync(f.fileno())
        os.chmod(temp,0o600);os.replace(temp,path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)

def report_receipts():
    info={}
    for key,name in RECEIPTS.items():
        p=REPORTS/name
        try:
            b=read(p)
            v=json.loads(b)
            if type(v) is not dict:
                raise Hold("HOLD_NOT_DICT")
            info[key]={"observed":True,
                "status":str(v.get("status",v.get("state","UNKNOWN")))[:140],
                "schema":str(v.get("schema",""))[:120],
                "age_seconds":round(time.time()-p.stat().st_mtime,1),
                "file_sha256":hashlib.sha256(b).hexdigest()}
            if key=="dl100_final":
                info[key]["downloaded_count"]=len(v.get("downloaded",[])) if type(v.get("downloaded")) is list else None
                info[key]["already_present_count"]=len(v.get("already_present",[])) if type(v.get("already_present")) is list else None
                info[key]["failed_count"]=len(v.get("failed",{})) if type(v.get("failed")) is dict else None
                info[key]["skipped_count"]=len(v.get("skipped",{})) if type(v.get("skipped")) is dict else None
                info[key]["effective_workers"]=v.get("effective_download_workers")
            if key=="dl100_exact_cleanup":
                for field in ("deleted_count","deleted_bytes","unique_weight_deleted"):
                    info[key][field]=v.get(field)
        except (OSError,ValueError,TypeError,Hold):
            info[key]={"observed":False,"status":"UNKNOWN_NO_NATIVE_REPORT"}
    return info

def weights_census():
    obj=jsonfile(MODEL_MAP)
    if type(obj) is not list or len(obj)!=91:
        raise Hold("HOLD_MODEL_CATALOG")
    records=[]
    seen=set()
    root_model=ROOT/"models"
    for row in obj:
        if type(row) is not dict:
            raise Hold("HOLD_MODEL_ROW")
        name,rel=row.get("name"),row.get("path")
        if type(name) is not str or name in seen:
            raise Hold("HOLD_MODEL_NAME")
        seen.add(name)
        if type(rel) is not str or not rel.startswith("models/"):
            raise Hold("HOLD_MODEL_PATH")
        parts=Path(rel).parts
        if ".." in parts or "." in parts:
            raise Hold("HOLD_PATH_TRAVERSAL")
        target=ROOT/rel
        try:
            if target.is_symlink() or root_model.resolve(strict=True) not in target.resolve(strict=False).parents:
                raise Hold("HOLD_UNTRUSTED_WEIGHT_PATH")
            count,total=0,0
            if target.is_dir():
                for base,ds,fs in os.walk(target,followlinks=False):
                    basep=Path(base)
                    ds[:]=[d for d in ds if not (basep/d).is_symlink()]
                    for fname in fs:
                        f=basep/fname
                        if f.is_symlink() or not f.suffix.lower() in WEIGHT_EXT:
                            continue
                        count+=1
                        if count>3000:
                            raise Hold("HOLD_TOO_MANY_MODEL_SHARDS")
                        total+=f.stat().st_size
            state="WEIGHTS_PRESENT_SHA_NOT_ATTESTED" if count else "NO_WEIGHTS_AT_EXPECTED_DISK_PATH"
        except (OSError,Hold):
            state="HOLD_UNVERIFIED_MODEL_PATH"
            count,total=0,0
        records.append({"name":name,"tier":row.get("tier"),
                        "status":state,"weight_files":count,
                        "weight_bytes":total})
    return {"source_records":len(obj),
            "disk_weight_dirs_present":sum(r["status"]=="WEIGHTS_PRESENT_SHA_NOT_ATTESTED" for r in records),
            "disk_weight_dirs_missing":sum(r["status"]=="NO_WEIGHTS_AT_EXPECTED_DISK_PATH" for r in records),
            "disk_weight_dirs_untrusted":sum(r["status"].startswith("HOLD") for r in records),
            "all_91_verified_sha256":False,"per_model":records}

def fleet_status():
    if FLEET.is_symlink() or not FLEET.is_file():
        return {"physical_15":False,"reason":"HOLD_FLEET_SOURCE"}
    try:
        p=subprocess.run([sys.executable,"-I","-B",str(FLEET),"--status"],
                         cwd=str(ROOT),capture_output=True,text=True,
                         timeout=30,stdin=subprocess.DEVNULL,check=False)
        d=json.loads(p.stdout[-200_000:])
        if type(d) is not dict:
            raise ValueError("NOT_DICT")
        physical=(p.returncode==0 and d.get("schema")=="nox.auto15.native-fleet.v12.8"
                  and d.get("physical_worker_pids_verified")==15
                  and d.get("physically_running_native_gated_workers")==15)
        return {"physical_15":physical,
                "worker_pids_verified":d.get("physical_worker_pids_verified",0),
                "owner_started_taskids_from_heartbeats":d.get("owner_started_task_ids_from_local_heartbeats",0),
                "worker_holds_count":len(d.get("worker_holds") or []),
                "combank_independent_accepted":False}
    except (OSError,ValueError,TypeError,subprocess.TimeoutExpired):
        return {"physical_15":False,"reason":"HOLD_NATIVE_FLEET_UNAVAILABLE"}

def system():
    d=os.statvfs(str(ROOT))
    stat_={"disk_free_gib":round(d.f_bavail*d.f_frsize/2**30,2)}
    try:
        stat_["boot_id"]=(Path("/proc/sys/kernel/random/boot_id").read_text().strip())[:100]
    except OSError:
        stat_["boot_id"]="UNKNOWN"
    stat_["STOP_markers"]=[n for n in STOP if os.path.lexists(str(ROOT/"state"/n))]
    return stat_

def main():
    if len(sys.argv)!=2 or sys.argv[1]!="--once":
        raise Hold("HOLD_EXPLICIT_READBACK_MODE")
    if ROOT.is_symlink() or not ROOT.is_dir() or REPORTS.is_symlink() or not REPORTS.is_dir():
        raise Hold("HOLD_K1_NATIVE_ROOT")
    result={"schema":SCHEMA,"observed_at":now(),"status":"HOLD",
            "source_vs_physical":"SEPARATELY_REPORTED",
            "all_91_models_loaded":False,"COMBANK_accepted_15_tasks":False,
            "S03_replay_attested":False,"host_boot_persistence_attested":False}
    try:
        result["system"]=system()
        result["receipts"]=report_receipts()
        result["weights"]=weights_census()
        result["auto15"]=fleet_status()
        if result["auto15"].get("physical_15") is True:
            result["status"]="FLEET_15_PHYSICAL_OBSERVED_NOT_PRODUCTION_ACCEPTED"
        else:
            result["status"]="HOLD_PHYSICAL_AUTO15_NOT_15"
    except (Hold,OSError,ValueError,TypeError) as e:
        result["status"]="HOLD"
        result["reason"]=str(e) if isinstance(e,Hold) else type(e).__name__
    atomic(OUT,result)
    print(json.dumps({"schema":SCHEMA,"status":result["status"],
                      "physical_workers":(result.get("auto15") or {}).get("worker_pids_verified",0),
                      "weights_disk_present":(result.get("weights") or {}).get("disk_weight_dirs_present",0),
                      "weights_catalog":91,
                      "combank_accepted_15":False,"report":str(OUT)},
                     ensure_ascii=False))
    return 0 if result["status"]=="FLEET_15_PHYSICAL_OBSERVED_NOT_PRODUCTION_ACCEPTED" else 75

if __name__=="__main__":
    try:sys.exit(main())
    except (Hold,OSError,ValueError,TypeError) as e:
        print(json.dumps({"schema":SCHEMA,"status":"HOLD","reason":
                          str(e) if isinstance(e,Hold) else type(e).__name__}))
        sys.exit(75)
