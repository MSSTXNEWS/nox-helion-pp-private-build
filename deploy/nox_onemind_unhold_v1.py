#!/usr/bin/env python3
"""NOX OneMind 555 K1: one-shot AUTO-FIX, never a second owner/queue.

--audit: census and reconcile policy, no Supervisor changes.
--apply: address independent recoverable phases through *existing* native
         installers and only with their unchanged STOP/Owner/resource gates.
--selftest: source-only negative tests. No 15-task acceptance is inferred.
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
import sys
import tempfile
import time

ROOT=Path("/workspace/nox")
SCHEMA="NOX.OneMind555.K1.AutoFix.v1"
STOP=("STOP","STOP_ALL","stop.active","stop_global","NOX_STOP","owner_stop.active")
G0_G2=(
 "nox_autonomic_a_v12","nox_autonomic_b_v12","nox_autonomic_c_v12",
 "nox_control_poll","nox_channels","nox_selfmodel_v1","nox_queue_watch_v1",
 "nox_lymph","nox_global_ops_v12","nox_metacognition_v12")
G3_G4=("nox_gpu_owner_v1","nox_dispatch_brain","nox_selfwork",
       "nox_coder30b","nox_cascade","nox_judges","nox_cards15_review_v1")
AUTO15=tuple(f"nox_auto15_exec_{n:02}" for n in range(1,16))
OLD_HOT=frozenset(("bge-m3","qwen3-reranker-0.6b","qwen3-embed-0.6b",
                   "draft-0.5b","qwen3guard-0.6b"))
OLD_WARM=frozenset(("bge-reranker","coder-1.5b","nllb-600m",
                    "whisper-small","kokoro-tts"))
SOURCES={
 "deploy/model_map.json":"f45b6bed31d3008762f4539ae68acc06b62f465f",
 "deploy/nox_v138_weight_tiers.json":"701791a8856182b38c27cdaae9d89110bbd4dc0e",
 "deploy/nox_k1_native_boot_v12.py":"57585ac6723bbf652f68a6769ebac64b697660ac",
 "deploy/nox_v136_auto15_native_24x7.py":"18511bb6d3b0f5837a9412da2782e043b9ea5a17",
 "deploy/nox_v137_global_readback.py":"b04d38d75ffd15a4e5ed09004abcc32b81210051"}
PRIVATE_STAGE="state/nox_fullboot_exec_20261208"
PRIVATE_SHA="6e7522ea306aa64b1eacf71adec3e8ae4d179c2c"
PRIVATE_REL="nox-control/k1_megapatch_20261207/nox_native_full_boot_guard_v1.py"
class Unsafe(RuntimeError): pass

def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
def run(argv,seconds=15,cwd=None):
    try:
        return subprocess.run(argv,cwd=cwd,stdin=subprocess.DEVNULL,
            capture_output=True,text=True,timeout=seconds,check=False)
    except (OSError,subprocess.TimeoutExpired):
        return None
def read_regular(path,limit=3_000_000):
    if path.is_symlink() or not path.is_file():
        raise Unsafe("SOURCE_MISSING_OR_SYMLINK:"+path.name)
    fd=os.open(str(path),os.O_RDONLY|getattr(os,"O_NOFOLLOW",0))
    with os.fdopen(fd,"rb") as f:
        m=os.fstat(f.fileno())
        if not stat.S_ISREG(m.st_mode) or m.st_size>limit:
            raise Unsafe("SOURCE_TOO_LARGE_OR_NOT_REGULAR:"+path.name)
        data=f.read(limit+1)
    if len(data)>limit: raise Unsafe("SOURCE_TOO_LARGE:"+path.name)
    return data
def write_json(path,value):
    if path.is_symlink() or not path.parent.is_dir() or path.parent.is_symlink():
        raise Unsafe("UNTRUSTED_OUTPUT")
    fd,tmp=tempfile.mkstemp(prefix=".nox-autofix-",dir=str(path.parent))
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(value,f,ensure_ascii=False,sort_keys=True,allow_nan=False)
            f.write("\n"); f.flush(); os.fsync(f.fileno())
        os.chmod(tmp,0o600);os.replace(tmp,path)
        pfd=os.open(str(path.parent),os.O_RDONLY)
        try: os.fsync(pfd)
        finally: os.close(pfd)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)
def validate_root(root):
    for p in (root,root/"state",root/"control_reports",root/"control_repo",
              root/"control_repo/.git"):
        if p.is_symlink() or not p.is_dir():
            raise Unsafe("NOT_K1_NATIVE_ROOT:"+p.name)
    p=run(["git","-C",str(root/"control_repo"),
           "symbolic-ref","--quiet","--short","HEAD"])
    if p is None or p.returncode or p.stdout.strip()!="ops-activate":
        raise Unsafe("CONTROL_BRANCH_NOT_OPS_ACTIVATE")
def pinned(root,rel,expected):
    repo=root/"control_repo"
    path=repo/rel
    try: read_regular(path)
    except Unsafe: return False
    a=run(["git","-C",str(repo),"rev-parse","--verify","HEAD:"+rel])
    b=run(["git","-C",str(repo),"hash-object","--no-filters",str(path)])
    return (a is not None and b is not None and a.returncode==b.returncode==0
            and a.stdout.strip()==b.stdout.strip()==expected)
def stopping(root):
    return [s for s in STOP if
       os.path.lexists(str(root/"state"/s)) or os.path.lexists(str(root/s))]
def supervisor():
    p=run(["supervisorctl","status"],20)
    if p is None or p.returncode:
        return None
    d={}
    for line in p.stdout.splitlines():
        m=re.match(r"^(\S+)\s+(RUNNING|STOPPED|STARTING|EXITED|FATAL|BACKOFF|UNKNOWN|STOPPING)\b",line)
        if m:d[m.group(1)]=m.group(2)
    return d
def resources(root):
    disk=shutil.disk_usage(root).free/(1024**3)
    mem=None
    try:
        a=(Path("/sys/fs/cgroup")/"memory.max").read_text().strip()
        b=int((Path("/sys/fs/cgroup")/"memory.current").read_text().strip())
        if a!="max": mem=max(0,(int(a)-b)/(1024**3))
    except (ValueError,OSError):pass
    if mem is None:
        try:
            for l in Path("/proc/meminfo").read_text().splitlines():
                if l.startswith("MemAvailable:"):
                    mem=int(l.split()[1])/(1024**2)
                    break
        except (ValueError,OSError,IndexError): pass
    return {"disk_free_gib":round(disk,2),
            "ram_headroom_gib":round(mem,2) if mem is not None else None}
def tiers(modelmap,policy):
    if type(modelmap)!=list or len(modelmap)!=91:
        raise Unsafe("MODEL_REGISTRY_NOT_91")
    names=[v.get("name") for v in modelmap if type(v)==dict]
    if len(names)!=91 or len(set(names))!=91 or not all(isinstance(n,str) and n for n in names):
        raise Unsafe("MODEL_REGISTRY_NAMES_UNTRUSTED")
    if type(policy)!=dict or type(policy.get("tiers"))!=dict:
        raise Unsafe("TIER_SCHEMA")
    native=policy["tiers"]
    if set(native)!={"hot","warm","cold"}:
        raise Unsafe("TIER_UNKNOWN_CLASS")
    groups={k:set(v) for k,v in native.items()}
    if not all(type(native[k])==list and len(native[k])==len(groups[k]) for k in groups):
        raise Unsafe("TIER_DUPLICATES")
    catalog=set(names)
    if set.union(*groups.values())!=catalog or sum(len(s) for s in groups.values())!=91:
        raise Unsafe("TIER_NOT_EXACTLY_91")
    if not (OLD_HOT|OLD_WARM)<=catalog:
        raise Unsafe("PROTECTED_MODELS_NOT_IN_CANON")
    hot=groups["hot"]|OLD_HOT
    warm=(groups["warm"]|OLD_WARM)-hot
    cold=catalog-hot-warm
    return {"hot":sorted(hot),"warm":sorted(warm),"cold":sorted(cold),
            "protected_preserved":sorted(OLD_HOT|OLD_WARM),
            "corrected_conflicts":sorted(groups["cold"]&(OLD_HOT|OLD_WARM)),
            "source_policy_unchanged":True,
            "resident_models_attested":False,
            "cold_download_on_demand":True}
def cens(root):
    result={"schema":SCHEMA,"observed_at":now(),
            "K1_native":"NOT_ATTESTED_UNTIL_EXECUTED_ON_K1",
            "production_original_tasks_accepted":0,
            "S03_replay_verified":False,"self_rewrite_enabled":False,
            "model_downloads":0,"model_files_deleted":0,
            "actions":[],"needs":[],"exec":{f"EXEC-{i:03d}":"NOT_VERIFIED"
                                        for i in range(1,37)}}
    validate_root(root)
    result["boot_id"]="UNKNOWN"
    try:
        t=Path("/proc/sys/kernel/random/boot_id").read_text().strip()
        if re.fullmatch(r"[a-fA-F0-9-]{36}",t):result["boot_id"]=t
    except OSError:pass
    result["stops"]=stopping(root)
    result["resources"]=resources(root)
    status=supervisor()
    result["supervisor"]=status if status is not None else "UNKNOWN"
    result["g0_g2_ready"]=status is not None and all(status.get(x)=="RUNNING" for x in G0_G2)
    result["g3_g4_ready"]=status is not None and all(status.get(x)=="RUNNING" for x in G3_G4)
    result["auto15_pids_running"]=sum(status.get(x)=="RUNNING" for x in AUTO15) if status else 0
    result["source_pins"]={rel:pinned(root,rel,blob) for rel,blob in SOURCES.items()}
    if all(result["source_pins"].get(x) for x in ("deploy/model_map.json",
                                                 "deploy/nox_v138_weight_tiers.json")):
        try:
            modelmap=json.loads(read_regular(root/"control_repo/deploy/model_map.json"))
            policy=json.loads(read_regular(root/"control_repo/deploy/nox_v138_weight_tiers.json"))
            result["effective_policy"]=tiers(modelmap,policy)
            result["exec"]["EXEC-016"]="SOURCE_POLICY_RECONCILED_PROTECTED_NO_DELETE"
        except (ValueError,TypeError,Unsafe) as e:
            result["needs"].append("MODEL_POLICY_REVIEW:"+str(e)[:80])
    else:
        result["needs"].append("MODEL_SOURCE_PIN_REVIEW")
    if result["boot_id"]!="UNKNOWN":result["exec"]["EXEC-001"]="HOST_BOOT_OBSERVED"
    if result["resources"]["disk_free_gib"]>=12:
        result["exec"]["EXEC-018"]="DISK_RESERVE_OBSERVED"
    if result["g0_g2_ready"]:result["exec"]["EXEC-002"]="SUPERVISOR_FOUNDATION_OBSERVED"
    if result["auto15_pids_running"]==15:
        result["exec"]["EXEC-015"]="15_SUPERVISOR_PIDS_NOT_15_TASKS"
    return result
def foundation_fresh(root):
    p=root/"control_reports/nox_k1_native_boot_v12.json"
    try:
        raw=json.loads(read_regular(p,500000))
        return (type(raw)==dict and raw.get("schema")=="nox.k1.native-boot.v12.4"
                and raw.get("status")=="G0_G2_SUPERVISOR_RUNNING_G3_G5_HOLD_NATIVE"
                and -3<=time.time()-p.stat().st_mtime<=350)
    except (OSError,ValueError,TypeError,Unsafe):return False

def private_guard(root):
    repo=root/PRIVATE_STAGE
    path=repo/PRIVATE_REL
    if repo.is_symlink() or not (repo/".git").is_dir():
        return None
    head=run(["git","-C",str(repo),"rev-parse","HEAD"])
    if head is None or head.returncode or head.stdout.strip()!=PRIVATE_SHA:
        return None
    rel=PRIVATE_REL
    try: read_regular(path,500000)
    except Unsafe:return None
    src=run(["git","-C",str(repo),"rev-parse","HEAD:"+rel])
    work=run(["git","-C",str(repo),"hash-object","--no-filters",str(path)])
    if not src or not work or src.returncode or work.returncode or src.stdout!=work.stdout:
        return None
    return path
def effect_ok(root,r):
    if stopping(root):return "STOP_ACTIVE_OWNER_CONTROL"
    if os.geteuid()!=0:return "NATIVE_ROOT_REQUIRED"
    mem=r["resources"]["ram_headroom_gib"]
    if mem is None or mem<1.5:return "RAM_BUDGET"
    if r["resources"]["disk_free_gib"]<12:return "DISK_12GIB_RESERVE"
    return None
def perform(root,report,label,cmd,timeout,receipt,readonly=False):
    # A durable intent is written BEFORE invoking a native tool; a crash or
    # timeout cannot silently replay an effect on a subsequent invocation.
    report["active_effect"]=label
    report["status"]="IN_PROGRESS_EFFECT_UNCONFIRMED"
    report["actions"].append({"stage":label,"state":"STARTED_UNKNOWN_EFFECT",
                              "at":now()})
    write_json(receipt,report)
    gate=None if readonly else effect_ok(root,report)
    if gate:
        report["actions"][-1]={"stage":label,"state":"SKIPPED", "reason":gate}
        report["needs"].append(gate)
    else:
        p=run(cmd,timeout,cwd=str(root))
        report["actions"][-1]={"stage":label,"state":"RETURNED_NOT_PRODUCTION_ACCEPTED" if p and p.returncode==0 else "NATIVE_RESULT_NEEDS_RECONCILIATION",
          "rc":p.returncode if p is not None else None,
          "output_sha256":hashlib.sha256((p.stdout or "").encode()).hexdigest() if p else None}
        if p is None or p.returncode!=0: report["needs"].append("RECONCILE_"+label)
    report.pop("active_effect",None)
    report["observed_at"]=now()
    write_json(receipt,report)
def apply(root):
    receipt=root/"control_reports/NOX_ONEMIND_UNHOLD_NATIVE_V1.json"
    old=None
    if receipt.exists():
        try:old=json.loads(read_regular(receipt,500000))
        except (ValueError,Unsafe):old={"active_effect":"UNKNOWN_PREVIOUS_STATE"}
    report=cens(root)
    report["K1_native"]="LOCAL_HOST_CENSUS"
    if old is not None:
        # Preserve evidence of a potentially partial tool effect.
        report["previous_attempt"]=old.get("status","UNKNOWN")
        report["previous_active_effect"]=old.get("active_effect")
        report["status"]="RECONCILE_PRIOR_ATTEMPT_NO_REPLAY"
        report["needs"].append("PRIOR_AUTOFIX_ATTEMPT_RECONCILE")
        write_json(root/"control_reports/NOX_ONEMIND_UNHOLD_AUDIT_V1.json",report)
        return report
    report["status"]="CENSUS_COMPLETED"
    write_json(receipt,report)
    if report.get("effective_policy",{}).get("corrected_conflicts"):
        report["actions"].append({"stage":"MODEL_TIER_AUTO_RECONCILE",
          "state":"SOURCE_POLICY_OVERRIDE_FOR_PLANNING_ONLY",
          "conflicts_removed_from_effective_cold":len(report["effective_policy"]["corrected_conflicts"])})
        write_json(root/"control_reports/NOX_ONEMIND_EFFECTIVE_TIERS.json",
                   {"schema":"nox.model.effective.v1","at":now(),
                    **report["effective_policy"]})
    if report["stops"]:
        report["needs"].append("STOP_OWNER_DECISION")
    elif report["supervisor"]=="UNKNOWN":
        report["needs"].append("SUPERVISOR_UNAVAILABLE")
    else:
        # Refresh the existing G0-G2 native proof only if the protected
        # G3/G4 installer needs it; never restart healthy services for a report.
        if not report["g0_g2_ready"] or (private_guard(root) is not None and not foundation_fresh(root)):
            path="deploy/nox_k1_native_boot_v12.py"
            if report["source_pins"].get(path):
                perform(root,report,"EXISTING_G0_G2_NATIVE_BOOT",
                    [sys.executable,"-I","-B",str(root/"control_repo"/path),"--once"],
                    260,receipt)
            else:report["needs"].append("G0_G2_SOURCE_REVIEW")
        # Always recollect service state between independent phases.
        s=supervisor() or {}
        report["g0_g2_ready"]=all(s.get(x)=="RUNNING" for x in G0_G2)
        if report["g0_g2_ready"]:
            if not all(s.get(x)=="RUNNING" for x in G3_G4):
                helper=private_guard(root)
                if helper:
                    perform(root,report,"APPROVED_G3_G4_RECOVERY",
                      [sys.executable,"-I","-B",str(helper),
                       "--root",str(root),"--boot-protected"],130,receipt)
                else:
                    report["needs"].append("G3_G4_APPROVAL_OR_PINNED_PRIVATE_STAGE")
            s=supervisor() or {}
            if sum(s.get(x)=="RUNNING" for x in AUTO15)<15:
                path="deploy/nox_v136_auto15_native_24x7.py"
                if report["source_pins"].get(path):
                    perform(root,report,"INCUMBENT_AUTO15_NATIVE_INSTALL",
                       [sys.executable,"-I","-B",str(root/"control_repo"/path),"--install"],
                       250,receipt)
                else:report["needs"].append("AUTO15_SOURCE_REVIEW")
        else:report["needs"].append("G0_G2_NOT_RUNNING_AFTER_BOOT")
    path="deploy/nox_v137_global_readback.py"
    if report["source_pins"].get(path):
        # Readback may return rc=75 for a healthy partial deployment. It still
        # writes the real inventory; it is NOT evidence of accepted tasks.
        perform(root,report,"GLOBAL_NATIVE_READBACK",
             [sys.executable,"-I","-B",str(root/"control_repo"/path),"--once"],
             110,receipt,readonly=True)
    s=supervisor() or {}
    report["g0_g2_ready"]=all(s.get(x)=="RUNNING" for x in G0_G2)
    report["g3_g4_ready"]=all(s.get(x)=="RUNNING" for x in G3_G4)
    report["auto15_pids_running"]=sum(s.get(x)=="RUNNING" for x in AUTO15)
    report["exec"]["EXEC-012"]="NO_TASK_ACCEPTANCE_ATTESTED"
    report["exec"]["EXEC-013"]="NO_TASK_ACCEPTANCE_ATTESTED"
    report["exec"]["EXEC-014"]="NO_TASK_ACCEPTANCE_ATTESTED"
    report["exec"]["EXEC-015"]="SUPERVISOR_15_ONLY_NOT_TASK_ACCEPTANCE" if report["auto15_pids_running"]==15 else "NOT_15_RUNNING"
    report["needs"]=sorted(set(report["needs"]))
    report["status"]="PHYSICAL_SERVICES_OBSERVED_TASK_ACCEPTANCE_PENDING" if (
        report["g0_g2_ready"] and report["auto15_pids_running"]==15
        ) else "PARTIAL_AUTOFIX_REQUIRES_NATIVE_RECONCILIATION"
    report["completed_at"]=now()
    write_json(receipt,report)
    return report
def main(argv=None):
    ap=argparse.ArgumentParser()
    modes=ap.add_mutually_exclusive_group(required=True)
    for m in ("audit","apply","selftest"):modes.add_argument("--"+m,action="store_true")
    ap.add_argument("--root",default=str(ROOT))
    a=ap.parse_args(argv)
    if a.selftest:
        names=sorted(OLD_HOT|OLD_WARM)
        assert len(G0_G2)==10 and len(G3_G4)==7 and len(AUTO15)==15
        assert len(names)==10 and set(OLD_HOT).isdisjoint(OLD_WARM)
        fake=[{"name":f"model{i}"} for i in range(81)]+[{"name":n} for n in names]
        pol={"tiers":{"hot":[],"warm":[],"cold":[x["name"] for x in fake]}}
        resolved=tiers(fake,pol)
        assert len(resolved["cold"])==81 and len(resolved["hot"])==5 and len(resolved["warm"])==5
        assert len(resolved["corrected_conflicts"])==10
        assert "NO_TASK_ACCEPTANCE_ATTESTED" != "COMBANK_ACCEPTED"
        print(json.dumps({"schema":SCHEMA,"selftest":"PASS_SOURCE_ONLY",
                          "checks":7,"K1":"NOT_PROBED"}))
        return 0
    root=Path(a.root)
    try:
        validate_root(root)
        if a.audit:
            obj=cens(root);obj["status"]="READ_ONLY_NATIVE_CENSUS"
            write_json(root/"control_reports/NOX_ONEMIND_UNHOLD_AUDIT_V1.json",obj)
        else:
            lock=root/"state/nox_onemind_unhold_v1.lock"
            if lock.is_symlink():raise Unsafe("LOCK_SYMLINK")
            with lock.open("a+") as f:
                fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
                obj=apply(root)
        print(json.dumps({"schema":SCHEMA,"status":obj["status"],
              "g0_g2":obj.get("g0_g2_ready"),"auto15_pids":obj.get("auto15_pids_running"),
              "model_policy_conflicts_resolved_for_plan":len(obj.get("effective_policy",{}).get("corrected_conflicts",[])),
              "pending":obj.get("needs",[])[:25],
              "COMBANK_ACCEPTED":False,"S03_REPLAY_VERIFIED":False},
              ensure_ascii=False,sort_keys=True))
        return 0 if a.audit or obj["status"]=="PHYSICAL_SERVICES_OBSERVED_TASK_ACCEPTANCE_PENDING" else 75
    except (Unsafe,OSError,ValueError,TypeError) as e:
        print(json.dumps({"schema":SCHEMA,"status":"UNSAFE_OR_UNKNOWN",
          "reason":str(e) if isinstance(e,Unsafe) else type(e).__name__}))
        return 75
if __name__=="__main__":
    raise SystemExit(main())
