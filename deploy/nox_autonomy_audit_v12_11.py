#!/usr/bin/env python3
"""NOX K1 autonomy v12.11: read-only native evidence, no second dispatcher.

No shell interpretation, model downloads, GPU changes, STOP bypass, S03/queue
writes, COMBANK writes, restarts or 24/7 daemon installation. Designed for
existing native poller: one bounded readback per source-pinned release.
"""
from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import tempfile
import time
import urllib.error
import urllib.request

ROOT=Path("/workspace/nox")
CHECKOUT=ROOT/"control_repo"
REPORTS=ROOT/"control_reports"
STATE=ROOT/"state"
OUTPUT=REPORTS/"NOX_AUTONOMY_V12_11_K1.json"
LOCK=STATE/"nox_autonomy_v12_11_audit.lock"
SCHEMA="nox.autonomy-evidence.v12.11"
STOP_NAMES=("STOP","STOP_ALL","stop.active","stop_global",
            "NOX_STOP","owner_stop.active")
MAX_REPORT=262144

def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat()

def atomic(p,data):
    if p.is_symlink() or p.parent.is_symlink() or not p.parent.is_dir():
        raise ValueError("HOLD_UNTRUSTED_OUTPUT")
    fd,temp=tempfile.mkstemp(prefix=".nox-autonomy-",dir=p.parent)
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as file:
            json.dump(data,file,ensure_ascii=False,sort_keys=True,allow_nan=False)
            file.write("\n");file.flush();os.fsync(file.fileno())
        os.chmod(temp,0o600)
        os.replace(temp,p)
    finally:
        if os.path.exists(temp):os.unlink(temp)

def regular_json(path,cap=MAX_REPORT):
    try:
        if path.is_symlink():return None
        fd=os.open(str(path),os.O_RDONLY|getattr(os,"O_NOFOLLOW",0))
        with os.fdopen(fd,"rb") as file:
            meta=os.fstat(file.fileno())
            if not stat.S_ISREG(meta.st_mode) or meta.st_size>cap:return None
            raw=file.read(cap+1)
        if len(raw)>cap:return None
        return json.loads(raw)
    except (OSError,ValueError,TypeError):
        return None

def recent_report(path,seconds=300):
    data=regular_json(path)
    try:age=time.time()-path.stat().st_mtime
    except OSError:return {"state":"MISSING"}
    if data is None or age<0 or age>seconds:return {
        "state":"STALE_OR_INVALID","age_s":round(age,1)}
    return {"state":"LOCAL_REPORT_FRESH_NOT_NATIVE_ACCEPTANCE",
            "age_s":round(age,1),"schema":data.get("schema"),
            "status":data.get("status") or data.get("state")}

def supervisor():
    try:
        p=subprocess.run(["supervisorctl","status"],capture_output=True,
             text=True,timeout=12,check=False,stdin=subprocess.DEVNULL)
        if p.returncode!=0:return {"state":"UNAVAILABLE","count":0}
        entries=[]
        for line in p.stdout.splitlines():
            tokens=line.split()
            if len(tokens)<2 or not tokens[0].startswith("nox_"):continue
            entries.append({"service":tokens[0][:80],"state":tokens[1][:20]})
        workers=[x for x in entries if re.fullmatch(r"nox_auto15_exec_\d\d",x["service"])]
        return {"state":"OBSERVED_SUPERVISOR_ONLY",
                "nox_services":len(entries),
                "auto15_registered":len(workers),
                "auto15_running":sum(x["state"]=="RUNNING" for x in workers),
                "auto15_unique_names":len({x["service"] for x in workers}),
                "real_native_task_ids":"NOT_ATTESTED",
                "real_combank_acceptance":"NOT_ATTESTED"}
    except (OSError,subprocess.TimeoutExpired):
        return {"state":"UNAVAILABLE","count":0}

def model_index(port):
    request=urllib.request.Request(
        "http://127.0.0.1:"+str(port)+"/v1/models",
        headers={"Accept":"application/json"})
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(request,timeout=3.0) as response:
            if response.status!=200:return {"state":"HTTP_NON_200"}
            raw=response.read(32769)
            if len(raw)>32768:return {"state":"OVERSIZED"}
            doc=json.loads(raw)
        if type(doc) is not dict:return {"state":"INVALID_MODEL_INDEX"}
        records=doc.get("data") or doc.get("models") or []
        if not isinstance(records,list):return {"state":"INVALID_MODEL_INDEX"}
        names=[]
        for rec in records[:15]:
            if isinstance(rec,dict):
                mid=rec.get("id") or rec.get("model")
                if isinstance(mid,str) and len(mid)<=160:
                    names.append(mid)
        return {"state":"MODEL_INDEX_RESPONDED_NOT_INFERENCE",
                "count":len(names),"models":names[:10]}
    except (OSError,urllib.error.URLError,urllib.error.HTTPError,
            TimeoutError,ValueError,TypeError):
        return {"state":"UNREACHABLE_OR_INVALID"}

def resource_sample():
    out={"disk_free_gib":None,"memory_headroom_gib":None,
         "gpu_free_mib":None,"gpu_utilization_pct":None}
    try:out["disk_free_gib"]=round(shutil.disk_usage(ROOT).free/2**30,3)
    except OSError:pass
    try:
        cg=Path("/sys/fs/cgroup")
        limit=(cg/"memory.max").read_text().strip()
        current=(cg/"memory.current").read_text().strip()
        if limit!="max":
            out["memory_headroom_gib"]=round(max(0,(int(limit)-int(current)))/2**30,3)
    except (OSError,ValueError):pass
    try:
        proc=subprocess.run(["nvidia-smi","--query-gpu=memory.free,utilization.gpu",
                             "--format=csv,noheader,nounits"],
                            text=True,capture_output=True,timeout=6,check=False)
        if proc.returncode==0 and proc.stdout:
            lines=proc.stdout.splitlines()
            metrics=[list(map(float,x.split(",")[:2])) for x in lines]
            if metrics:
                out["gpu_free_mib"]=round(min(x[0] for x in metrics),1)
                out["gpu_utilization_pct"]=round(max(x[1] for x in metrics),1)
    except (OSError,ValueError,subprocess.TimeoutExpired):pass
    return out

def source_equality():
    live=ROOT/"razum/selfwork.py"
    source=CHECKOUT/"deploy/razum/selfwork.py"
    try:
        if live.is_symlink() or source.is_symlink():
            return "HOLD_SYMLINK"
        if not live.is_file() or not source.is_file():
            return "UNAVAILABLE"
        def sha(path):
            h=hashlib.sha256()
            with path.open("rb") as f:
                for piece in iter(lambda:f.read(1024*1024),b""):
                    h.update(piece)
            return h.hexdigest()
        return "IDENTICAL_SOURCE" if sha(live)==sha(source) else "SOURCE_DRIFT_MERGE_REQUIRED"
    except OSError:return "UNAVAILABLE"

def native_owner_status():
    bind=regular_json(STATE/"nox_owner_auto15_binding.json",32768)
    owner=ROOT/"ops/nox_native_owner_port_v12.py"
    if not isinstance(bind,dict) or bind.get("approved") is not True:
        return "HOLD_NO_APPROVED_BINDING"
    if not owner.is_file() or owner.is_symlink():
        return "HOLD_NO_OWNER_ADAPTER"
    if not (isinstance(bind.get("owner_port_sha256"),str) and
            re.fullmatch(r"[a-f0-9]{64}",bind["owner_port_sha256"])):
        return "HOLD_OWNER_SHA_INVALID"
    # Exact SHA only; file existence and binding are NOT sufficient attestation.
    try:
        h=hashlib.sha256(owner.read_bytes()).hexdigest()
    except OSError:return "HOLD_OWNER_UNREADABLE"
    if h!=bind["owner_port_sha256"]:
        return "HOLD_OWNER_SHA_DRIFT"
    return "BINDING_SOURCE_MATCH_NATIVE_CLAIM_UNVERIFIED"

def slot_report(number):
    file=REPORTS/("slot"+str(number)+".txt")
    try:
        st=file.stat()
        if not stat.S_ISREG(st.st_mode) or file.is_symlink():
            return "HOLD_UNTRUSTED_REPORT"
        if st.st_size>1024*1024:return "HOLD_TOO_LARGE"
        with file.open("rb") as inp:
            first=inp.readline(256).decode("ascii","replace")
        match=re.match(r"^# slot\d+\.cmd .* rc=([-0-9]+|TIMEOUT|ERR)",first)
        return ("REPORTED_"+match.group(1) if match else
                "PRESENT_UNPARSABLE_NOT_ACCEPTED")
    except OSError:return "MISSING"

def inspect():
    if ROOT.is_symlink() or not ROOT.is_dir():
        raise ValueError("HOLD_ROOT")
    if CHECKOUT.is_symlink() or not (CHECKOUT/".git").is_dir():
        raise ValueError("HOLD_K1_CHECKOUT")
    if any(not x.is_dir() or x.is_symlink() for x in (REPORTS,STATE)):
        raise ValueError("HOLD_STATE_OR_REPORT_DIR")
    return {
        "schema":SCHEMA,"observed_utc":utc(),
        "status":"NATIVE_CENSUS_ONLY_NO_ACCEPTANCE",
        "owner":native_owner_status(),
        "stop_markers":[n for n in STOP_NAMES if (STATE/n).exists()],
        "model_routes":{str(p):model_index(p) for p in (8813,8832,8833,8200)},
        "resources":resource_sample(),
        "supervisor":supervisor(),
        "selfwork_live_source":source_equality(),
        "slots":{str(p):slot_report(p) for p in (606,607,97635,97637,97638)},
        "source_reports":{
            "coder":recent_report(REPORTS/"nox_coder_fastlane_v12_9.json"),
            "fleet":recent_report(REPORTS/"nox_auto15_native_fleet_v12_8.json"),
            "express":recent_report(REPORTS/"NOX_EXPRESS_REINSTALL_V12_10.json"),
            "combank":recent_report(REPORTS/"nox_combank_native_v12.json"),
        },
        "code_generation_e2e_verified":False,
        "web_release_e2e_verified":False,
        "distillation_training_verified":False,
        "new_production_combank_receipt_verified":False,
        "note":"GET /v1/models, process existence and fresh local receipts are not POST, ToolPort effects, or COMBANK",
    }

def main(argv=None):
    a=argparse.ArgumentParser()
    a.add_argument("--once",action="store_true",required=True)
    a.parse_args(argv)
    try:
        if LOCK.is_symlink():raise ValueError("HOLD_LOCK_PATH")
        with LOCK.open("a+") as fp:
            try:fcntl.flock(fp,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:raise ValueError("HOLD_DUPLICATE_CENSUS")
            result=inspect()
    except (ValueError,OSError) as exc:
        result={"schema":SCHEMA,"observed_utc":utc(),
                "status":"HOLD_"+type(exc).__name__,
                "new_production_combank_receipt_verified":False}
    try:atomic(OUTPUT,result)
    except (OSError,ValueError):pass
    print(json.dumps(result,ensure_ascii=False,sort_keys=True))
    return 0 if result["status"].startswith("NATIVE_CENSUS") else 75

if __name__=="__main__":
    raise SystemExit(main())
