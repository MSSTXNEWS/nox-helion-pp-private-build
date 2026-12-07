#!/usr/bin/env python3
"""NOX MEGA-FAST K1 native census: original read-only inspection.

Reuses current 91-model registry and G0-G5 service manifest. Does not
download, delete, restart, claim, touch S03/COMBANK, or infer model health
from one PID. A file's presence is never a SHA integrity verdict.
"""
from __future__ import annotations
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile
import time

SCHEMA="nox.k1.megafast-census.v12"
ROOT=Path("/workspace/nox")
FILE_CAP=4_000_000

def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat()

def read_regular_json(path,cap=FILE_CAP):
    try:
        if path.is_symlink():return None
        with path.open("rb") as f:
            st=os.fstat(f.fileno())
            if not stat.S_ISREG(st.st_mode) or st.st_size>cap:return None
            raw=f.read(cap+1)
        if len(raw)>cap:return None
        return json.loads(raw)
    except (OSError,ValueError,TypeError):
        return None

def atomic(path,data):
    if path.is_symlink() or not path.parent.is_dir():
        raise ValueError("HOLD_REPORT_DEST")
    fd,temp=tempfile.mkstemp(prefix=".nox-census-",dir=str(path.parent))
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(data,f,ensure_ascii=False,sort_keys=True,allow_nan=False)
            f.write("\n");f.flush();os.fsync(f.fileno())
        os.chmod(temp,0o600);os.replace(temp,path)
    finally:
        if os.path.exists(temp):os.unlink(temp)

def sup_snapshot():
    try:
        r=subprocess.run(["supervisorctl","status"],capture_output=True,
                         text=True,timeout=8,check=False)
        if r.returncode!=0:return None
        out={}
        for line in r.stdout.splitlines():
            p=line.split()
            if len(p)<2:continue
            state=p[1]
            if state not in ("RUNNING","STOPPED","FATAL","BACKOFF","EXITED",
                             "STARTING","STOPPING","UNKNOWN"):
                continue
            out[p[0]]=state
        return out
    except (OSError,subprocess.TimeoutExpired):
        return None

def cgroup():
    try:
        base=Path("/sys/fs/cgroup")
        m=(base/"memory.max").read_text().strip()
        n=int((base/"memory.current").read_text().strip())
        return {"memory_max_bytes":int(m) if m!="max" else None,
                "memory_current_bytes":n}
    except (OSError,ValueError):
        return {"memory_max_bytes":None,"memory_current_bytes":None}

def gpu():
    try:
        p=subprocess.run(["nvidia-smi","--query-gpu=memory.used,memory.total,utilization.gpu",
                          "--format=csv,noheader,nounits"],capture_output=True,text=True,timeout=6)
        if p.returncode!=0:return {"state":"UNVERIFIED"}
        return {"state":"DRIVER_REPORTED","sample":p.stdout.strip()[:200]}
    except (OSError,subprocess.TimeoutExpired):
        return {"state":"UNVERIFIED"}

def model_inventory(root,rows):
    """Bounded nested check: HF/ONNX weights need not be top-level files.

    This proves only existence of a plausible weight file, not SHA, load
    compatibility or that a route actually answers inference requests.
    """
    found=0
    absent=0
    ambiguous=0
    results=[]
    exts={".gguf",".safetensors",".onnx",".bin",".pt",".pth",".ckpt"}
    permitted=(root/"models").resolve(strict=False)
    for row in rows:
        name=row.get("name")
        route=row.get("path")
        if type(name) is not str or type(route) is not str:
            raise ValueError("HOLD_REGISTRY_BAD_FIELDS")
        p=Path(route)
        if not p.is_absolute():p=root/p
        if not (p==permitted or permitted in p.parents) and not (
                str(p).startswith("/dev/shm/nox/")):
            state="PATH_OUTSIDE_MODEL_ROOT_UNVERIFIED"
            ambiguous+=1
        elif p.is_symlink():
            state="SYMLINK_NEEDS_SOURCE_CHECK"
            ambiguous+=1
        elif not p.is_dir():
            state="NOT_AT_REGISTERED_PATH"
            absent+=1
        else:
            try:
                dirs=[(p,0)]
                scanned=0
                exists=False
                nonempty=False
                scan_limited=False
                while dirs and not exists and not scan_limited:
                    current,depth=dirs.pop()
                    with os.scandir(current) as listing:
                        for item in listing:
                            scanned+=1
                            nonempty=True
                            if scanned>2500:
                                scan_limited=True
                                break
                            if item.is_symlink():
                                continue
                            if item.is_file(follow_symlinks=False) and (
                                    Path(item.name).suffix.lower() in exts):
                                exists=True
                                break
                            if depth<4 and item.is_dir(follow_symlinks=False):
                                dirs.append((Path(item.path),depth+1))
                if exists:
                    state="WEIGHT_FILE_PRESENT_SHA_UNVERIFIED"
                    found+=1
                elif scan_limited:
                    state="SCAN_LIMIT_REACHED_UNVERIFIED"
                    ambiguous+=1
                elif nonempty:
                    state="DIRECTORY_NONEMPTY_BUT_WEIGHT_UNVERIFIED"
                    ambiguous+=1
                else:
                    state="EMPTY_DIRECTORY"
                    absent+=1
            except OSError:
                state="UNREADABLE"
                ambiguous+=1
        results.append({"name":name,"registered_path":route,"state":state})
    return {"count":len(rows),"directories_with_plausible_weight_file":found,
            "not_at_registered_path_or_empty":absent,
            "unverified_or_ambiguous":ambiguous,"entries":results}

def report_age(path):
    if not path.is_file() or path.is_symlink():
        return {"state":"MISSING_OR_UNREADABLE"}
    o=read_regular_json(path)
    try:age=time.time()-path.stat().st_mtime
    except OSError:return {"state":"UNREADABLE"}
    return {"state":"REPORT_UNTRUSTED_DATA","age_seconds":round(age,2),
            "fresh_120s":-2<=age<=120,
            "report_state":o.get("state",o.get("status","UNSPECIFIED"))
                 if isinstance(o,dict) else "UNPARSEABLE"}

def inspect(root):
    if root!=ROOT or root.is_symlink() or not root.is_dir():
        raise RuntimeError("HOLD_NOT_K1_ROOT")
    control=root/"control_repo"
    manifest=read_regular_json(control/"deploy/nox_autonomic_full_boot_v12.json")
    rows=read_regular_json(control/"deploy/model_map.json")
    if type(rows) is not list or not 80<=len(rows)<=110:
        raise RuntimeError("HOLD_MODEL_REGISTRY_INVALID")
    if type(manifest) is not dict or type(manifest.get("services")) is not list:
        raise RuntimeError("HOLD_SERVICE_GRAPH_INVALID")
    native_sup=sup_snapshot()
    services=[]
    for item in manifest["services"]:
        name=item.get("name")
        if not isinstance(name,str):continue
        state="SUPERVISOR_UNAVAILABLE" if native_sup is None else native_sup.get(name,"PROGRAM_NOT_LISTED")
        services.append({"name":name,"group":item.get("group"),
                         "supervisor":state,
                         "semantic_task_accepted":"NOT_PROVEN",
                         "policy_auto_start":item.get("automatic_start",False)})
    disk=shutil.disk_usage(root)
    reports={n:report_age(root/p) for n,p in {
        "dl100_launch":"control_reports/nox_dl100_launch.json",
        "dl100_final":"control_reports/nox_dl100_final.json",
        "selfwork_auto15":"control_reports/nox_selfwork15_516.json",
        "selfmodel":"state/nox_autonomy_cortex_v12/snapshot.json",
        "sm01_operational":"/var/lib/nox-selfmodel-v1/snapshot.json",
        "dl100_attempt_error":"control_reports/nox_dl100_attempt_error.json"}.items()}
    states={item["name"]:item["supervisor"] for item in services}
    p0_required=("nox_control_poll","nox_selfmodel_v1","nox_gpu_owner_v1",
                 "nox_dispatch_brain","nox_selfwork","nox_coder30b",
                 "nox_judges","nox_cards15_review_v1",
                 "nox_selfwork_auto15")
    process_holds=[{"service":name,"observed_state":states.get(name,"UNKNOWN"),
                    "required":"NATIVE_OWNER_OR_SUPERVISOR_ATTESTATION"}
                   for name in p0_required if states.get(name)!="RUNNING"]
    output={
        "schema":SCHEMA,"observed_at_utc":utc(),
        "kind":"K1_LOCAL_READBACK_IF_EXECUTED_ON_K1",
        "models":model_inventory(root,rows),
        "services":services,
        "services_running":sum(x["supervisor"]=="RUNNING" for x in services),
        "supervisor_observation":"SUCCESS" if native_sup is not None else "UNVERIFIED",
        "reports":reports,
        "p0_process_holds":process_holds,
        "p0_integration_gates":{
          "native_owner_cas_stop_lease":"NOT_ATTESTED",
          "step0_ready_real_task":"NOT_ATTESTED",
          "three_original_coders_route":"NOT_ATTESTED",
          "independent_reviewer_same_artifact":"NOT_ATTESTED",
          "combank_exact_receipt":"NOT_ATTESTED",
          "first_measured_self_patch":"NOT_ATTESTED",
          "authoritative_s03_replay":"NOT_ATTESTED",
          "dl100_end_to_end_inference":"NOT_ATTESTED"},
        "disk":{"total_bytes":disk.total,"free_bytes":disk.free},
        "cgroup":cgroup(),"gpu":gpu(),
        "important_unregistered_model_roles":[
            name for name,pattern in (("CMI-MEM-4B","cmi"),("LFM3-1.7B-QAD","lfm"))
            if not any(pattern in str(x.get("name","")).lower() for x in rows)
        ],
        "model_shas_verified":False,
        "native_owner_verified":False,
        "auto15_concurrent_model_tasks_verified":False,
        "combank_acceptance_verified":False,
        "no_downloads_or_deletions":True,
    }
    return output

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--root",default="/workspace/nox")
    parser.add_argument("--once",action="store_true")
    args=parser.parse_args()
    if not args.once:parser.error("--once required")
    result=inspect(Path(args.root))
    atomic(ROOT/"control_reports/nox_k1_megafast_census_v12.json",result)
    print(json.dumps({k:v for k,v in result.items() if k not in ("models","services")},
                     ensure_ascii=False,sort_keys=True))
if __name__=="__main__":
    main()
