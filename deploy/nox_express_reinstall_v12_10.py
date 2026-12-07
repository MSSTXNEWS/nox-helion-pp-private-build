#!/usr/bin/env python3
"""NOX v12.10 EXPRESS reinstall/activation; no test suites and no Linux reboot.

One existing GitHub control poller, one native owner, one S03, one queue,
one COMBANK. Re-installs only safe NOX application control-plane components.
The live chat/S03/queue/GPU owner and existing weights are NOT overwritten.
Unknown native owner or busy GPU -> HOLD; never substitute a fake PASS.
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
import signal
import stat
import subprocess
import sys
import tempfile
import time
import urllib.request

ROOT=Path("/workspace/nox")
REPO=ROOT/"control_repo"
DEPLOY=REPO/"deploy"
STATE=ROOT/"state"
REPORTS=ROOT/"control_reports"
MANIFEST=DEPLOY/"nox_express_reinstall_v12_10_manifest.json"
REPORT=REPORTS/"NOX_EXPRESS_REINSTALL_V12_10.json"
LOCK=STATE/"nox_express_reinstall_v12_10.lock"
BACKUPS=STATE/"express_reinstall_v12_10"
STOP=("STOP","STOP_ALL","stop.active","stop_global",
      "NOX_STOP","owner_stop.active")
SNAP_FILES=("state/nox_env.json","state/nox_compute.env",
            "state/web_branch","state/lymph.json")
OWNER_BIND=STATE/"nox_owner_auto15_binding.json"
SCHEMA="nox.release.express.v12.10"
MODEL_PATH="models/candidates/lfm3-1.7b-qad-q4"
MAX_SOURCE=4_000_000
MAX_SNAPSHOT=2_000_000
GIB=2**30
class Hold(Exception): pass

def iso():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
def shatxt(data):
    return hashlib.sha256(data).hexdigest()

def regular(path, cap=MAX_SOURCE):
    if path.is_symlink():raise Hold("HOLD_SYMLINK_"+path.name)
    fd=os.open(str(path),os.O_RDONLY | getattr(os,"O_NOFOLLOW",0))
    with os.fdopen(fd,"rb") as f:
        meta=os.fstat(f.fileno())
        if not stat.S_ISREG(meta.st_mode) or meta.st_size>cap:
            raise Hold("HOLD_NOT_REGULAR_OR_OVERSIZED_"+path.name)
        data=f.read(cap+1)
    if len(data)>cap:raise Hold("HOLD_SIZE_LIMIT_"+path.name)
    return data

def jsonfile(path, cap=MAX_SOURCE):
    v=json.loads(regular(path,cap))
    if type(v) is not dict:raise Hold("HOLD_JSON_NOT_OBJECT_"+path.name)
    return v

def atomic(path, data):
    if path.is_symlink() or path.parent.is_symlink() or not path.parent.is_dir():
        raise Hold("HOLD_ATOMIC_PATH_"+path.name)
    fd,temp=tempfile.mkstemp(prefix=".nox-express-",dir=str(path.parent))
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(data);f.flush();os.fsync(f.fileno())
        os.chmod(temp,0o600)
        os.replace(temp,path)
    finally:
        if os.path.exists(temp):os.unlink(temp)

def report_save(obj):
    if REPORTS.is_dir() and not REPORTS.is_symlink():
        atomic(REPORT,(json.dumps(obj,ensure_ascii=False,sort_keys=True,
                 separators=(",",":"),allow_nan=False)+"\n").encode("utf-8"))

def run(args, seconds=100):
    proc=None
    try:
        proc=subprocess.Popen(args,stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
            encoding="utf-8",errors="replace",text=True,
            cwd=str(ROOT),start_new_session=True)
        try:
            stdout,_=proc.communicate(timeout=seconds)
            return {"exit_code":proc.returncode,
                    "stdout_tail":stdout[-1200:].replace("\x00",""),
                    "timeout":False}
        except subprocess.TimeoutExpired:
            try:os.killpg(proc.pid,signal.SIGKILL)
            except OSError:pass
            try:proc.communicate(timeout=8)
            except Exception:pass
            return {"exit_code":124,"stdout_tail":"TIMEOUT","timeout":True}
    except OSError as e:
        return {"exit_code":125,"stdout_tail":type(e).__name__,"timeout":False}

def stopping():
    if not STATE.is_dir() or STATE.is_symlink():raise Hold("HOLD_OWNER_STATE_UNKNOWN")
    present=[n for n in STOP if (STATE/n).exists()]
    if present:raise Hold("HOLD_STOP_"+",".join(present))

def system_resources():
    st=os.statvfs(str(ROOT))
    free=st.f_bavail*st.f_frsize/GIB
    total=st.f_blocks*st.f_frsize/GIB
    used=None;limit=None;cpu=None
    try:
        base=Path("/sys/fs/cgroup")
        used=int((base/"memory.current").read_text().strip())
        m=(base/"memory.max").read_text().strip()
        if m.isdecimal():limit=int(m)
        q=(base/"cpu.max").read_text().split()
        if len(q)==2 and q[0].isdigit() and q[1].isdigit():
            cpu=round(int(q[0])/int(q[1]),3)
    except (OSError,ValueError,ZeroDivisionError):pass
    nv=run(["nvidia-smi","--query-gpu=memory.free,memory.total",
            "--format=csv,noheader,nounits"],6)
    return {"disk_free_gib":round(free,2),"disk_total_gib":round(total,2),
            "ram_headroom_gib":round((limit-used)/GIB,2)
             if limit and used is not None else None,
            "cpu_quota":cpu,
            "gpu_free_total_text":nv["stdout_tail"][:150] if nv["exit_code"]==0
                         else "UNKNOWN"}

def latest_sha(path):
    tracked=run(["git","-C",str(REPO),"rev-parse","--verify","HEAD:"+path],12)
    work=run(["git","-C",str(REPO),"hash-object","--no-filters",
              str(REPO/path)],12)
    if tracked["exit_code"] or work["exit_code"]:
        raise Hold("HOLD_UNTRUSTED_GIT_"+path.replace("/","_"))
    tracked=tracked["stdout_tail"].strip()
    if (not re.fullmatch(r"[a-f0-9]{40}",tracked) or
            work["stdout_tail"].strip()!=tracked):
        raise Hold("HOLD_SOURCE_DIRTY_"+path.replace("/","_"))
    return tracked

def load_sources():
    if ROOT.resolve()!=Path("/workspace/nox") or not (REPO/".git").is_dir():
        raise Hold("HOLD_K1_REPO_ABSENT")
    if not REPORTS.is_dir() or REPORTS.is_symlink():
        raise Hold("HOLD_REPORT_DIR_ABSENT")
    stopping()
    manifest=jsonfile(MANIFEST)
    if manifest.get("schema")!="nox.release.express.v12.10" or (
          manifest.get("guards",{}).get("skip_test_suites") is not True):
        raise Hold("HOLD_EXPRESS_MANIFEST_INVALID")
    reg=jsonfile(DEPLOY/"nox_supercode_v12_contract.json",3_000_000)
    counts=reg.get("counts",{})
    if len(reg.get("entries",[]))<4524 or counts.get("DEP",0)<34:
        raise Hold("HOLD_EXPRESS_IDS_MISSING")
    if counts.get("MOD")!=91 or counts.get("MIC")!=28 or counts.get("ORG")!=15:
        raise Hold("HOLD_CANONICAL_COMPONENT_DRIFT")
    if len(reg.get("namespace_codes",{}))!=74:
        raise Hold("HOLD_NAMESPACE_DRIFT")
    micro=jsonfile(DEPLOY/"nox_micro_runtime_policy_v12_6.json")
    if len(micro.get("roles",[]))!=28:raise Hold("HOLD_MICRO_ROLES_MISSING")
    names=("deploy/nox_express_reinstall_v12_10_manifest.json",
           "deploy/nox_express_reinstall_v12_10.py",
           "deploy/nox_supercode_v12_contract.json",
           "deploy/nox_k1_native_boot_v12.py",
           "deploy/nox_passport_runtime_v12_7.py",
           "deploy/nox_auto15_native_megafleet_v12_8.py")
    pins={key:latest_sha(key) for key in names}
    return manifest,pins

def supervisor_status():
    """Read the full status rather than the truncated 1200-character log tail."""
    try:
        p=subprocess.run(["supervisorctl","status"],capture_output=True,
             text=True,encoding="utf-8",errors="replace",timeout=12,check=False)
    except (OSError,subprocess.TimeoutExpired):
        raise Hold("HOLD_SUPERVISOR_UNAVAILABLE")
    if p.returncode!=0:raise Hold("HOLD_SUPERVISOR_UNAVAILABLE")
    out={}
    for line in p.stdout.splitlines():
        a=line.split()
        if len(a)>=2 and a[1] in ("RUNNING","STOPPED","EXITED",
            "FATAL","BACKOFF","STARTING","STOPPING","UNKNOWN"):
            out[a[0]]=a[1]
    return out

def make_backup(runid,pins):
    stopping()
    if BACKUPS.is_symlink():raise Hold("HOLD_BACKUP_ROOT_SYMLINK")
    BACKUPS.mkdir(mode=0o700,exist_ok=True)
    if BACKUPS.is_symlink():raise Hold("HOLD_BACKUP_DIR_SYMLINK")
    folder=BACKUPS/runid
    folder.mkdir(mode=0o700,exist_ok=False)
    copies=[]
    for rel in SNAP_FILES:
        path=ROOT/rel
        if not path.exists():continue
        raw=regular(path,MAX_SNAPSHOT)
        dest=folder/path.name
        # The allowlist has unique basenames; never clobber backup.
        fd=os.open(str(dest),os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,"wb") as f:
            f.write(raw);f.flush();os.fsync(f.fileno())
        digest=shatxt(raw)
        if shatxt(regular(dest,MAX_SNAPSHOT))!=digest:
            raise Hold("HOLD_BACKUP_READBACK_"+path.name)
        copies.append({"source":rel,"backup":str(dest.relative_to(ROOT)),
                       "sha256":digest,"bytes":len(raw)})
    inv={
      "schema":"nox.express.rollback.manifest.v12.10",
      "release_id":runid,"created_at":iso(),
      "git_source_blobs":pins,"snapshots":copies,
      "S03_NOT_COPIED_OR_MODIFIED":True,
      "S03_NATIVE_OWNER_BACKUP_AND_REPLAY_UNATTESTED":True,
      "MODEL_WEIGHTS_NOT_COPIED_OR_MODIFIED":True,
      "HOST_REBOOT_NOT_PERFORMED":True,
      "full_original_recovery_requires_existing_external_backup":True
    }
    atomic(folder/"rollback_manifest.json",
      (json.dumps(inv,sort_keys=True,ensure_ascii=False)+"\n").encode())
    return inv

def stage_model(m,report):
    stopping()
    resource=system_resources()
    minfree=max(float(m["max_bytes"])/GIB+60,60)
    if resource["disk_free_gib"] < minfree:
        return {"state":"HOLD_DISK_RESERVE","free":resource["disk_free_gib"],
                "required":round(minfree,2)}
    if resource["ram_headroom_gib"] is None or resource["ram_headroom_gib"]<18:
        return {"state":"HOLD_RAM_RESOURCE"}
    root=ROOT/"models"
    if root.is_symlink() or not root.is_dir():
        return {"state":"HOLD_MODEL_ROOT_UNKNOWN"}
    target_dir=ROOT/MODEL_PATH
    if target_dir.is_symlink():return {"state":"HOLD_MODEL_STAGING_LINK"}
    target_dir.mkdir(parents=True,mode=0o700,exist_ok=True)
    file=target_dir/m["name"]
    if file.is_symlink():return {"state":"HOLD_SYMLINK_CANDIDATE"}
    def checksum(path):
        h=hashlib.sha256();n=0
        with path.open("rb") as f:
            while True:
                block=f.read(1024*1024)
                if not block:break
                n+=len(block)
                if n>m["max_bytes"]:raise Hold("HOLD_OVERSIZE_MODEL")
                h.update(block)
        return h.hexdigest(),n
    if file.exists():
        digest,n=checksum(file)
        return {"state":"STAGED_HASH_ONLY_NOT_LOADED" if digest==m["sha256"]
                else "HOLD_EXISTING_MODEL_HASH_MISMATCH",
                "sha256_valid":digest==m["sha256"],"bytes":n}
    part=target_dir/(m["name"]+".nox-v1210.part")
    if part.exists():return {"state":"HOLD_PREVIOUS_PARTIAL_PRESENT"}
    fd=os.open(str(part),os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    start=time.monotonic();h=hashlib.sha256();size=0
    try:
        req=urllib.request.Request(m["url"],headers={
             "User-Agent":"NOX-v12.10-express-exact-sha"})
        with os.fdopen(fd,"wb") as out:
            with urllib.request.urlopen(req,timeout=18) as response:
                while True:
                    if time.monotonic()-start>160:raise Hold("HOLD_NETWORK_DEADLINE")
                    stopping()
                    b=response.read(1024*1024)
                    if not b:break
                    size+=len(b)
                    if size>m["max_bytes"] or system_resources()["disk_free_gib"]<60:
                        raise Hold("HOLD_DOWNLOAD_SIZE_OR_DISK")
                    out.write(b);h.update(b)
            out.flush();os.fsync(out.fileno())
        if h.hexdigest()!=m["sha256"]:
            raise Hold("HOLD_REMOTE_MODEL_SHA256")
        os.replace(part,file)
        return {"state":"STAGED_HASH_ONLY_NOT_LOADED",
                "bytes":size,"sha256_valid":True,"model":m["name"],
                "license_review_before_live":True}
    except Exception:
        try:part.unlink()
        except OSError:pass
        raise

def owner_approved():
    try:
        v=jsonfile(OWNER_BIND,32768)
        if v.get("schema")!="nox.owner-auto15-binding.v12" or v.get("approved") is not True:
            return False
        p=ROOT/"ops"/"nox_native_owner_port_v12.py"
        if not p.is_file() or p.is_symlink():return False
        return shatxt(regular(p,1_000_000))==v.get("owner_port_sha256")
    except (OSError,ValueError,Hold,TypeError):
        return False

def safe_restart_selfstate(before):
    """Restart only read-only metacognition when exact Supervisor source is known."""
    name="nox_metacognition_v12"
    if before.get(name)!="RUNNING":
        return {"state":"NOT_RESTARTED_ABSENT_OR_STOPPED"}
    conf=Path("/etc/supervisor/conf.d")/(name+".conf")
    if not conf.is_file() or conf.is_symlink():
        return {"state":"HOLD_UNKNOWN_SUPERVISOR_CONFIG"}
    # Exact executable path: reject unknown wrappers and supervisor definitions.
    raw=regular(conf,30000).decode("utf-8","replace")
    matches=[ln for ln in raw.splitlines() if ln.startswith("command=")]
    if len(matches)!=1 or "control_repo/deploy/nox_metacognition_v12.py" not in matches[0]:
        return {"state":"HOLD_UNRECOGNIZED_INSTALLED_SELFSTATE_CODE"}
    if ("--serve" not in matches[0] or
        "nox_metacognition_v12.py" not in matches[0]):
        return {"state":"HOLD_UNRECOGNIZED_SELFSTATE_COMMAND"}
    stopping()
    p=run(["supervisorctl","restart",name],25)
    status=supervisor_status().get(name)
    if p["exit_code"]!=0 or status not in ("RUNNING","STARTING"):
        rescue=run(["supervisorctl","start",name],25)
        return {"state":"HOLD_RESTART_FAILED_RESTORE_ATTEMPT",
                "exit_code":p["exit_code"],"restore_exit":rescue["exit_code"]}
    return {"state":"SINGLE_SELFSTATE_SERVICE_RESTARTED_NOT_E2E_TESTED",
            "supervisor":status}

def main():
    a=argparse.ArgumentParser()
    mode=a.add_mutually_exclusive_group(required=True)
    mode.add_argument("--apply",action="store_true")
    mode.add_argument("--preflight",action="store_true")
    args=a.parse_args()
    report={
       "schema":SCHEMA,"started":iso(),"mode":"APPLY" if args.apply else "PREFLIGHT",
       "status":"HOLD",
       "test_suites_executed":0,"benchmarks_executed":0,
       "host_rebooted":False,"S03_modified":False,
       "task_queue_modified":False,"old_weights_deleted":0,
       "model_inference_performed":False,
       "native_15_tasks_accepted":"NOT_ATTESTED",
       "native_COMBANK_receipts":"NOT_ATTESTED",
       "steps":{}
    }
    try:
        if STATE.is_symlink() or not STATE.is_dir():
            raise Hold("HOLD_OWNER_STATE_UNKNOWN")
        manifest,pins=load_sources()
        report["source_blobs"]=pins
        report["resources_before"]=system_resources()
        if args.preflight:
            report["status"]="SOURCE_PREFLIGHT_NO_OPERATIONS"
            report_save(report)
            print(json.dumps({"schema":SCHEMA,"status":report["status"]}))
            return 0
        with LOCK.open("a+") as lk:
            try:fcntl.flock(lk.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:raise Hold("HOLD_PARALLEL_REINSTALL")
            stopping()
            start=supervisor_status()
            report["supervisor_before"]={x:start.get(x,"UNKNOWN") for x in
                ("nox_control_poll","nox_metacognition_v12","nox_channels",
                 "nox_gpu_owner_v1","nox_selfwork","nox_cascade","nox_coder30b")}
            runid="NXR-20261207-"+str(os.getpid())+"-"+str(int(time.time()))
            report["backup"]=make_backup(runid,pins)
            report["steps"]["BACKUP"]="SMALL_CONFIG_SHA_READBACK_SOURCE_ONLY"
            report_save(report)
            stopping()
            # Rebuild derived passport; no model, task, S03 or COMBANK mutations.
            passport=run([sys.executable,"-I",str(DEPLOY/"nox_passport_runtime_v12_7.py"),
                        "--install","--deploy",str(DEPLOY),"--root",str(ROOT)],95)
            report["steps"]["PASSPORT_INSTALL"]=passport
            report_save(report)
            if passport["exit_code"]!=0:raise Hold("HOLD_PASSPORT_COMPILE_INSTALL")
            # Trusted native boot manages G0-G2 only and refuses live owner bypass.
            stopping()
            boot=run([sys.executable,"-I",str(DEPLOY/"nox_k1_native_boot_v12.py"),
                     "--once"],200)
            report["steps"]["G0_G2_BRINGUP"]=boot
            report_save(report)
            # K1 installation may legitimately HOLD on absent Supervisor or quorum.
            # Do not hide that by starting an alternative dispatcher.
            if boot["exit_code"]!=0:
                report["steps"]["G0_G2_NOTE"]="HOLD_PARTIAL_OR_UNKNOWN_NATIVE_BOOT"
            stopping()
            # Physical workers only when existing native binding is explicitly approved.
            if owner_approved() and system_resources()["ram_headroom_gib"] is not None and (
                  system_resources()["ram_headroom_gib"]>=18):
                fleet=run([sys.executable,"-I",
                    str(DEPLOY/"nox_auto15_native_megafleet_v12_8.py"),
                    "--install"],180)
                report["steps"]["AUTO15_NATIVE_GATED"]=fleet
            else:
                report["steps"]["AUTO15_NATIVE_GATED"]={"state":"HOLD_NATIVE_OWNER_OR_RAM"}
            report_save(report)
            stopping()
            # Download is optional and cold-only: exact SHA required, no live swap.
            models=manifest.get("download_candidates",[])
            if len(models)==1 and models[0].get("candidate_id")=="MCAND-001":
                try:report["steps"]["MODEL_STAGING"]=stage_model(models[0],report)
                except (OSError,ValueError,Hold,TimeoutError) as e:
                    report["steps"]["MODEL_STAGING"]={
                      "state":"HOLD_STAGE_FAILED","error_type":type(e).__name__}
            else:report["steps"]["MODEL_STAGING"]={"state":"HOLD_UNAPPROVED_DOWNLOAD_MANIFEST"}
            report_save(report)
            stopping()
            # User requested express NO TESTS: one controlled process refresh,
            # not a destructive OS reboot or unowned G3-G5 restart.
            report["steps"]["NOX_SAFE_RELAUNCH"]=safe_restart_selfstate(start)
            # Without tests/new-model native acceptance old weight retirement
            # is not safe; preserve them, log exact reason and provenance.
            retirement=jsonfile(DEPLOY/"nox_model_printpatch_manifest_v12_6.json")
            retirements=retirement.get("retirement_plan",[])
            report["steps"]["OLD_WEIGHT_RETIRE"]={
              "state":"HOLD_NO_ACCEPTED_REPLACEMENT_OR_INDEPENDENT_ROLLBACK",
              "candidates":len(retirements),
              "dry_run_source_ids":[v.get("id") for v in retirements],
              "protected_ids":["DEL-007","DEL-008","DEL-009"],
              "models_deleted":0,"eligible_after":"COMBANK_SHA_AND_NO_CONSUMERS"}
            report["steps"]["MICRO_FASTLANE"]={
              "state":"SEPARATE_SOURCE_PINNED_SLOT_REQUIRES_NATIVE_EXECUTION",
              "script":"deploy/nox_micro_fastlane_v12_10.py",
              "slot":"control/slot97637.cmd",
              "reason":"bounded poller timeout; avoid concurrent downloads"}
            report["resources_after"]=system_resources()
            report["completed"]=iso()
            boot_ok=boot["exit_code"]==0
            restart_state=report["steps"]["NOX_SAFE_RELAUNCH"]["state"]
            if boot_ok and not restart_state.startswith("HOLD_"):
                report["status"]="EXPRESS_G0_G2_ACTIVATION_ATTEMPTED_G3_G5_NATIVE_NOT_ATTESTED"
                exit_code=0
            else:
                report["status"]="PARTIAL_HOLD_CHECK_NATIVE_REPORTS_NO_FAKE_PASS"
                exit_code=75
            report_save(report)
            print(json.dumps({"schema":SCHEMA,"status":report["status"],
                "g0_g2_rc":boot["exit_code"],
                "model":report["steps"]["MODEL_STAGING"]["state"],
                "safe_restart":restart_state,
                "old_weights_deleted":0,
                "native_production_accepted":False},ensure_ascii=False),flush=True)
            return exit_code
    except Exception as e:
        report["status"]="HOLD"
        report["reason"]=str(e)[:160] if isinstance(e,Hold) else type(e).__name__
        report["completed"]=iso()
        try:report_save(report)
        except Exception:pass
        print(json.dumps({"schema":SCHEMA,"status":"HOLD",
              "reason":report["reason"],"test_suites_executed":0,
              "host_rebooted":False},ensure_ascii=False),flush=True)
        return 75

if __name__=="__main__":
    raise SystemExit(main())
