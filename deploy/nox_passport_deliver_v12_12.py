#!/usr/bin/env python3
"""NOX HELION v12.12: deliver a source-pinned passport addendum to native K1.

This is a STAGING action through the incumbent poller, not a second poller,
TaskAdmin, owner, COMBANK or S03. It does not activate a new guardian binary,
touch model weights, remove files, restart services, modify TaskIDs or claim
that any AUTO process is running. It never clears intentional STOP flags.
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
import stat
import subprocess
import sys
import tempfile

ROOT=Path("/workspace/nox")
CHECKOUT=ROOT/"control_repo"
PASS_REL="deploy/nox_passport_integrated_v12_12.json"
PASS_BLOB="3b751e0a30b7d9a390ef09237cb97432b5e1dc93"
SELF_REL="deploy/nox_passport_deliver_v12_12.py"
REPORT_NAME="NOX_PASSPORT_V12_12_DELIVERY.json"
TARGET_NAME="candidate_v12_12.json"
SCHEMA="NOX.Passport.Delivery.v12.12"
STOP=("STOP","STOP_ALL","stop.active","stop_global","NOX_STOP","owner_stop.active")
EXPECTED_COUNTS={"original_TaskIDs":4524,"models":91,"hot":39,
                 "warm":17,"cold":35,"auto_workers":15,"roles":30,
                 "mechanisms_candidates":555,"exec_criteria":36,
                 "av_criteria":50,"au_criteria":71,"source_only_improvements":176}

class Hold(Exception):pass

def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
def digest(data):
    return hashlib.sha256(data).hexdigest()
def regular(path,maximum=400000):
    if path.is_symlink() or not path.is_file():
        raise Hold("FILE_MISSING_OR_SYMLINK:"+path.name)
    fd=os.open(str(path),os.O_RDONLY|getattr(os,"O_NOFOLLOW",0))
    with os.fdopen(fd,"rb") as f:
        m=os.fstat(f.fileno())
        if not stat.S_ISREG(m.st_mode) or m.st_size<=0 or m.st_size>maximum:
            raise Hold("FILE_KIND_OR_SIZE:"+path.name)
        data=f.read(maximum+1)
    if len(data)>maximum:raise Hold("FILE_TOO_LARGE")
    return data
def git(repo,args):
    try:
        p=subprocess.run(["git","-C",str(repo)]+list(args),
            stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,text=True,timeout=12,check=False)
        return p.stdout.strip() if p.returncode==0 else None
    except (OSError,subprocess.TimeoutExpired):return None
def stopping(root):
    return [s for s in STOP if any(os.path.lexists(str(p/s))
                  for p in (root,root/"state"))]
def validate(data):
    obj=json.loads(data)
    if type(obj)!=dict or obj.get("schema")!="NOX.Passport.Integrated.v12.12.DeepReview":
        raise Hold("PASSPORT_SCHEMA")
    counts=obj.get("authoritative_ids",{})
    for k,n in EXPECTED_COUNTS.items():
        if counts.get(k)!=n:raise Hold("CANON_DRIFT:"+k)
    blocks=obj.get("plan_blocks");rows=obj.get("improvements")
    stages=obj.get("executable_queue")
    if type(blocks)!=list or len(blocks)!=22:raise Hold("BLOCK_COUNT")
    if type(rows)!=list or len(rows)!=176:raise Hold("IMPROVEMENT_COUNT")
    if type(stages)!=list or len(stages)!=18:raise Hold("STAGE_COUNT")
    if len(set(r["id"] for r in rows))!=176:raise Hold("IMPROVEMENT_DUPLICATE_ID")
    if len(set(b["id"] for b in blocks))!=22:raise Hold("BLOCK_DUPLICATE_ID")
    if len(set(x["id"] for x in stages))!=18:raise Hold("STAGE_DUPLICATE_ID")
    if any(x.get("status")!="PROPOSED_SOURCE_SPEC_NOT_NATIVE" for x in rows):
        raise Hold("FALSE_IMPLEMENTATION_PASS")
    prev=obj.get("retained_previous_passport",{})
    if len(prev.get("models",[]))!=91 or prev.get("source_counts",{}).get("original_task_ids")!=4524:
        raise Hold("MASTER_PASSPORT_NOT_PRESERVED")
    models=prev["models"]
    if {t:sum(x.get("tier")==t for x in models) for t in ("hot","warm","cold")}!={
        "hot":39,"warm":17,"cold":35}:
        raise Hold("MODEL_TIER_DRIFT")
    if obj.get("new_micro_candidate_catalog",{}).get("count")!=26:
        raise Hold("MICRO_RESEARCH_COUNT")
    if obj.get("operational_truth",{}).get("native_15_running")!="UNKNOWN_NOT_ATTESTED":
        raise Hold("FALSE_NATIVE_WORKER_PASS")
    if obj.get("next_safe_delivery",{}).get("staging_only") is not True:
        raise Hold("NO_SILENT_ACTIVE_SWAP")
    required={"ONE_INCUMBENT_POLLER","ONE_OWNERPORT","ONE_TASKADMIN_QUEUE",
        "ONE_COMBANK_SINGLE_ACCEPTANCE_WRITER","ONE_S03_MEMORY_WRITER",
        "NO_COLD_WEIGHT_BACKUPS","NO_CLEAR_INTENTIONAL_STOP",
        "NO_REPLAY_UNKNOWN_EFFECT","NO_PRIVATE_TRAINING_DATA",
        "NO_FAKE_K1_PASS_FROM_SOURCE_CI"}
    if not required.issubset(set(obj.get("invariants",[]))):
        raise Hold("SAFETY_INVARIANTS_MISSING")
    return obj

def validate_source(root):
    for p in (root,root/"state",root/"control_reports",
              root/"control_repo",root/"control_repo/.git"):
        if p.is_symlink() or not p.is_dir():
            raise Hold("NATIVE_DIRECTORY_NOT_TRUSTED:"+p.name)
    repo=root/"control_repo"
    if git(repo,["symbolic-ref","--quiet","--short","HEAD"])!="ops-activate":
        raise Hold("CONTROL_BRANCH_DRIFT")
    if git(repo,["rev-parse","HEAD:"+PASS_REL])!=PASS_BLOB:
        raise Hold("PASSPORT_SOURCE_PIN")
    if git(repo,["hash-object","--no-filters",str(repo/PASS_REL)])!=PASS_BLOB:
        raise Hold("PASSPORT_WORKTREE_CHANGED")
    if git(repo,["rev-parse","HEAD:"+SELF_REL])!=git(repo,["hash-object","--no-filters",str(Path(__file__))]):
        raise Hold("DELIVERY_EXEC_SOURCE_CHANGED")
    data=regular(repo/PASS_REL,220000)
    return data,validate(data),git(repo,["rev-parse","HEAD"])

def atomic(path,blob):
    if path.is_symlink() or not path.parent.is_dir() or path.parent.is_symlink():
        raise Hold("UNTRUSTED_OUTPUT_PARENT")
    fd,temp=tempfile.mkstemp(prefix=".nox-passport-",dir=str(path.parent))
    try:
        with os.fdopen(fd,"wb") as stream:
            stream.write(blob);stream.flush();os.fsync(stream.fileno())
        os.chmod(temp,0o600)
        os.replace(temp,path)
        df=os.open(str(path.parent),os.O_RDONLY|getattr(os,"O_DIRECTORY",0))
        try:os.fsync(df)
        finally:os.close(df)
    finally:
        if os.path.exists(temp):os.unlink(temp)

def report(root,doc,commit,sha,stage_state):
    out={"schema":SCHEMA,"observed_at":utc(),
         "status":"STAGED_CANDIDATE_NOT_APPLIED_ON_K1",
         "source_head":commit,"git_blob":PASS_BLOB,
         "sha256":sha,"original_TaskIDs_preserved":4524,
         "source_improvement_count":176,"blocks":22,"k1_steps":18,
         "micro_research_models":26,"deployed_micro_models":None,
         "stage_state":stage_state,
         "live_guardian_version_activated":False,
         "model_downloads_started":False,
         "model_files_deleted":False,
         "ownerport_mutated":False,"new_TaskIDs_created":0,
         "COMBANK_ACCEPTED":False,"S03_REPLAY_VERIFIED":False,
         "FLEET_15_PHYSICAL_ATTESTED":False,
         "native_15_worker_pid_readback":None,
         "owner_approval_for_cutover_required":True}
    try:
        out["native_host_boot_id"]=regular(Path("/proc/sys/kernel/random/boot_id"),200).decode().strip()
    except (Hold,OSError,UnicodeDecodeError):
        out["native_host_boot_id"]="UNKNOWN"
    dest=root/"control_reports"/REPORT_NAME
    atomic(dest,(json.dumps(out,ensure_ascii=False,sort_keys=True)+"\n").encode())
    check=json.loads(regular(dest,20000))
    if check.get("sha256")!=sha or check.get("status")!=out["status"]:
        raise Hold("REPORT_READBACK_FAILED")
    return out

def do_stage(root):
    if os.geteuid()!=0 or root!=ROOT:raise Hold("K1_ROOT_REQUIRED")
    data,doc,commit=validate_source(root)
    if stopping(root):raise Hold("OWNER_STOP_ACTIVE")
    state=root/"state/nox_passports"
    if state.is_symlink():raise Hold("STAGE_ROOT_SYMLINK")
    if not state.exists():state.mkdir(mode=0o700)
    if not state.is_dir():raise Hold("STAGE_ROOT_NOT_DIR")
    fd=os.open(str(state),os.O_RDONLY|getattr(os,"O_DIRECTORY",0))
    os.close(fd)
    target=state/TARGET_NAME
    lock=state/"delivery.lock"
    if lock.is_symlink() or target.is_symlink():raise Hold("UNTRUSTED_TARGET")
    with lock.open("a+") as lk:
        try:fcntl.flock(lk,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise Hold("PARALLEL_DELIVERY")
        if target.exists():
            if regular(target,220000)!=data:raise Hold("PRIOR_DIFFERENT_PASSPORT_NO_OVERWRITE")
            stage="ALREADY_STAGED_IDENTICAL_SOURCE"
        else:
            atomic(target,data)
            if regular(target,220000)!=data:raise Hold("STAGE_READBACK_FAILED")
            stage="STAGED_NEW_SOURCE_VERIFIED"
        return report(root,doc,commit,digest(data),stage)

def selftest():
    assert len(EXPECTED_COUNTS)==12
    assert len(STOP)==6 and PASS_REL.startswith("deploy/")
    assert SCHEMA=="NOX.Passport.Delivery.v12.12"
    assert PASS_BLOB=="3b751e0a30b7d9a390ef09237cb97432b5e1dc93"
    return {"schema":SCHEMA,"selftest":"SOURCE_ONLY_PASS","checks":4,"K1":"NOT_PROBED"}

def main(argv=None):
    cli=argparse.ArgumentParser()
    mode=cli.add_mutually_exclusive_group(required=True)
    for x in ("selftest","audit","stage"):
        mode.add_argument("--"+x,action="store_true")
    cli.add_argument("--root",default=str(ROOT))
    a=cli.parse_args(argv);root=Path(a.root)
    if a.selftest:
        print(json.dumps(selftest(),sort_keys=True));return 0
    try:
        if a.audit:
            raw,doc,commit=validate_source(root)
            value={"schema":SCHEMA,"status":"SOURCE_PINNED_READ_ONLY_NOT_APPLIED",
                   "source_head":commit,"sha256":digest(raw),
                   "blocks":22,"improvements":176,"models":91,
                   "FLEET_15_PHYSICAL_ATTESTED":False,
                   "COMBANK_ACCEPTED":False,"S03_REPLAY_VERIFIED":False}
        else:value=do_stage(root)
        print(json.dumps(value,ensure_ascii=False,sort_keys=True))
        return 0
    except (Hold,OSError,ValueError,TypeError,KeyError) as e:
        print(json.dumps({"schema":SCHEMA,
              "status":"HOLD_NO_FAKE_NATIVE_SUCCESS",
              "reason":str(e)[:160] if isinstance(e,Hold) else type(e).__name__,
              "FLEET_15_PHYSICAL_ATTESTED":False},sort_keys=True))
        return 75
if __name__=="__main__":raise SystemExit(main())
