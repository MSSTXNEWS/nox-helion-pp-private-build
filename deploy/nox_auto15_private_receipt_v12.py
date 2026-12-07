#!/usr/bin/env python3
"""NOX first-party narrow readback to previously approved PERSONAL Drive OAuth.

Only a compact sanitized physical-observer aggregate is uploaded. No raw
K1 logs, queue texts, TaskIDs, S03, COMBANK rows, secrets, keys, or credentials.
Existing state/drive_sync.json must attest an already configured personal
rclone remote (not service account or shared drive). Otherwise HOLD.
"""
from __future__ import annotations
import configparser
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import tempfile

R=Path("/workspace/nox")
LOCAL=R/"control_reports/nox_auto15_physical_boot_v12.json"
OUT=R/"control_reports/nox_auto15_private_delivery_v12.json"
PIPE=R/"state/drive_sync.json"
SCHEMA="nox.auto15.physical.private-delivery.v12"

def atomic(p,v):
    if p.is_symlink() or not p.parent.is_dir():
        raise RuntimeError("HOLD_DELIVERY_PATH")
    fd,temp=tempfile.mkstemp(prefix=".nox15delivery-",dir=str(p.parent))
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(v,f,ensure_ascii=False,sort_keys=True)
            f.write("\n");f.flush();os.fsync(f.fileno())
        os.chmod(temp,0o600);os.replace(temp,p)
    finally:
        if os.path.exists(temp):os.unlink(temp)

def readjson(p,max_bytes):
    try:
        if p.is_symlink():return None
        fd=os.open(str(p),os.O_RDONLY|getattr(os,"O_NOFOLLOW",0))
        with os.fdopen(fd,"rb") as f:
            st=os.fstat(f.fileno())
            if not stat.S_ISREG(st.st_mode) or st.st_size>max_bytes:return None
            b=f.read(max_bytes+1)
        return json.loads(b) if len(b)<=max_bytes else None
    except (OSError,ValueError,TypeError):
        return None

def existing_personal_remote():
    record=readjson(PIPE,131072)
    if not isinstance(record,dict):return None,"NO_EXISTING_SYNC_STATE"
    method=record.get("method")
    if type(method) is not str or not re.fullmatch(r"rclone:[a-zA-Z0-9._-]{1,60}",method):
        return None,"NO_PREAPPROVED_RCLONE_REMOTE"
    remote=method.partition(":")[2]
    items=((record.get("info") or {}).get("candidates") or [])
    matches=[c for c in items if type(c) is dict and c.get("remote")==remote]
    if len(matches)!=1:return None,"NO_SINGLE_APPROVED_REMOTE"
    candidate=matches[0]
    conf=Path(str(candidate.get("conf","")))
    if not conf.is_absolute() or conf.is_symlink():
        return None,"UNTRUSTED_RCLONE_CONFIG_PATH"
    try:
        st=conf.stat()
        if not stat.S_ISREG(st.st_mode) or (st.st_mode&0o022):
            return None,"UNTRUSTED_RCLONE_CONFIG"
        parser=configparser.RawConfigParser(interpolation=None)
        parser.read(str(conf))
        if not parser.has_section(remote):
            return None,"REMOTE_SECTION_MISSING"
        if parser.get(remote,"type",fallback="")!="drive" or not parser.get(remote,"token",fallback=""):
            return None,"NOT_PERSONAL_DRIVE_OAUTH"
        if (parser.get(remote,"service_account_file",fallback="") or
            parser.get(remote,"service_account_credentials",fallback="") or
            parser.get(remote,"team_drive",fallback="")):
            return None,"EXTERNAL_OR_TEAM_DRIVE_FORBIDDEN"
    except (OSError,configparser.Error):
        return None,"DRIVE_CONFIG_INVALID"
    # The chosen remote was previously selected by the user's existing sync.
    return {"remote":remote,"conf":str(conf),
            "root":parser.get(remote,"root_folder_id",fallback="")},"APPROVED_EXISTING_PERSONAL_REMOTE"

def run():
    report={"schema":SCHEMA,"observed_utc":dt.datetime.now(dt.timezone.utc).isoformat(),
            "state":"HOLD","upload_count":0,"secrets_uploaded":False,
            "task_contents_uploaded":False,"K1_production_auto15":"NOT_ATTESTED"}
    receipt=readjson(LOCAL,262144)
    if not isinstance(receipt,dict) or receipt.get("schema")!="nox.auto15.physical.observers.v12.6":
        report["reason"]="NO_K1_NATIVE_DIAGNOSTIC_RECEIPT"
        atomic(OUT,report);return report
    remote,reason=existing_personal_remote()
    if not remote:
        report["reason"]=reason
        atomic(OUT,report);return report
    raw=LOCAL.read_bytes()
    fingerprint=hashlib.sha256(raw).hexdigest()
    count=receipt.get("physical_processes_verified")
    if type(count) is not int or not 0<=count<=15:
        report["reason"]="INVALID_WORKER_COUNT"
        atomic(OUT,report);return report
    clean={
      "schema":SCHEMA,"source":"NOX_K1_PHYSICAL_BOOT_LOCAL",
      "source_receipt_sha256":fingerprint,
      "observed_utc":receipt.get("last_observed_utc",receipt.get("observed_utc")),
      "status":str(receipt.get("status","UNKNOWN"))[:90],
      "physical_diagnostic_agents_verified":count,
      "desired_physical_agents":15,
      "production_auto15_running":False,
      "production_native_task_ids":"NOT_ATTESTED",
      "independent_combank_acceptance":"NOT_ATTESTED",
      "no_private_task_data_transferred":True,
    }
    filename="NOX_AUTO15_PHYSICAL_BOOT_"+fingerprint[:16]+".json"
    temp_fd,temp=tempfile.mkstemp(prefix=".nox15public-",suffix=".json",
                                 dir=str(R/"control_reports"))
    try:
        with os.fdopen(temp_fd,"w",encoding="utf-8") as f:
            json.dump(clean,f,sort_keys=True,ensure_ascii=False)
            f.write("\n");f.flush();os.fsync(f.fileno())
        command=["rclone","copyto",temp,
                 remote["remote"]+":"+filename,
                 "--ignore-existing","--no-traverse"]
        if remote["root"]:command.append("--drive-root-folder-id="+remote["root"])
        try:
            p=subprocess.run(command,capture_output=True,timeout=60,
                             env=dict(os.environ,RCLONE_CONFIG=remote["conf"]))
            if p.returncode==0:
                report.update(state="SANITIZED_UPLOAD_RCLONE_RETURNED_SUCCESS",
                              upload_count=1,filename=filename,
                              source_receipt_sha256=fingerprint,
                              physical_diagnostic_agents_verified=count)
            else:
                report["reason"]="RCLONE_RETURN_CODE_"+str(p.returncode)
        except (OSError,subprocess.TimeoutExpired):
            report["reason"]="RCLONE_UNAVAILABLE_OR_TIMEOUT"
    finally:
        os.unlink(temp)
    # This proves a local upload command returned success, NOT remote provider
    # readback or accepted production tasks.
    atomic(OUT,report)
    return report

if __name__=="__main__":
    try:print(json.dumps(run(),ensure_ascii=False,sort_keys=True))
    except Exception as e:
        print(json.dumps({"schema":SCHEMA,"state":"HOLD_RUNTIME",
                          "error_type":type(e).__name__}))
        raise SystemExit(75)
