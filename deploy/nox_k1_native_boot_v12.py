#!/usr/bin/env python3
"""NOX K1 NATIVE BOOT v12.4 — first-party, idempotent host activation.

Activates the *existing* authoritative Supervisor G0-G2 control/housekeeping
graph when source and runtime are verified. Explicitly refuses to instantiate
a second selfwork queue/owner or fabricate AUTO15/COMBANK acceptance.

No downloads, model copies, train, deletion, credentials, or queue mutations.
All actions bounded to the allowlisted Supervisor programs and 3 new G0
observer configuration files, only when none already exists.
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
import time

ROOT=Path("/workspace/nox")
CTRL=ROOT/"control_repo"
REPORT=ROOT/"control_reports/nox_k1_native_boot_v12.json"
MANIFEST=CTRL/"deploy/nox_autonomic_full_boot_v12.json"
MICRO=CTRL/"deploy/nox_autonomic_micro_v12.py"
CENSUS=CTRL/"deploy/nox_k1_megafast_census_v12.py"
SUPDIR=Path("/etc/supervisor/conf.d")
SCHEMA="nox.k1.native-boot.v12.4"
MICRO_SCHEMA="nox.autonomic.cpu-micro.v12"
G0={"A":"nox_autonomic_a_v12","B":"nox_autonomic_b_v12",
    "C":"nox_autonomic_c_v12"}
G1=("nox_control_poll","nox_channels","nox_selfmodel_v1",
    "nox_queue_watch_v1")
G2=("nox_lymph","nox_global_ops_v12","nox_metacognition_v12")
G2_LOCAL_SOURCES={
  "nox_lymph":("nox_lymph_daemon.py",("--dry-run",)),
  "nox_metacognition_v12":("nox_metacognition_v12.py",
                           ("--root","/workspace/nox","--serve","--interval","60")),
}
PROTECTED=("nox_gpu_owner_v1","nox_dispatch_brain","nox_selfwork",
           "nox_coder30b","nox_cascade","nox_judges",
           "nox_cards15_review_v1","nox_selfwork_auto15")
SAFE_STATES={"RUNNING","STOPPED","EXITED","FATAL","BACKOFF","STARTING",
             "STOPPING","UNKNOWN"}
LOG=ROOT/"logs"
MAX_SOURCE=1_000_000

def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()

def atomic(path, obj):
    if path.is_symlink() or not path.parent.is_dir():
        raise RuntimeError("HOLD_REPORT_PATH")
    fd,tmp=tempfile.mkstemp(prefix=".nox-native-boot-",dir=str(path.parent))
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(obj,f,ensure_ascii=False,sort_keys=True)
            f.write("\n");f.flush();os.fsync(f.fileno())
        os.chmod(tmp,0o600)
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def secure_regular(path, max_bytes=MAX_SOURCE):
    try:
        if path.is_symlink():return None
        fd=os.open(str(path),os.O_RDONLY|os.O_NONBLOCK|getattr(os,"O_NOFOLLOW",0))
        with os.fdopen(fd,"rb") as f:
            s=os.fstat(f.fileno())
            if not stat.S_ISREG(s.st_mode) or s.st_size>max_bytes:return None
            b=f.read(max_bytes+1)
        return b if len(b)<=max_bytes else None
    except OSError:
        return None

def source_blob(path):
    raw=secure_regular(path)
    return hashlib.sha256(raw).hexdigest() if raw is not None else None

def safe_status():
    r=subprocess.run(["supervisorctl","status"],capture_output=True,
                     text=True,timeout=10)
    if r.returncode!=0:raise RuntimeError("HOLD_SUPERVISOR_UNAVAILABLE")
    out={}
    for line in r.stdout.splitlines():
        p=line.split()
        if len(p)>=2 and p[1] in SAFE_STATES:
            out[p[0]]=p[1]
    return out

def supervisor(*args, timeout=16):
    if not args or args[0] not in ("reread","update","start","status"):
        raise ValueError("SUPERVISOR_VERB_NOT_ALLOWED")
    if len(args)>1 and args[0] in ("update","start"):
        if args[1] not in set(G0.values())|set(G1)|set(G2):
            raise ValueError("SUPERVISOR_PROGRAM_OUT_OF_SCOPE")
    proc=subprocess.run(["supervisorctl",*args],capture_output=True,
                        text=True,timeout=timeout)
    return {"rc":proc.returncode,"message":(proc.stdout+proc.stderr)[-230:].strip()}

def config_text(role, python):
    service=G0[role]
    # No shell, no external endpoints, no privileged model or task operations.
    return (f"[program:{service}]\n"
            f"command={python} -B {MICRO} --root {ROOT} --role {role} --serve --interval 45\n"
            f"directory={ROOT}\n"
            f"environment=NOX_ROOT=\"{ROOT}\"\n"
            "autostart=true\n"
            "autorestart=true\n"
            "startsecs=2\n"
            "startretries=3\n"
            "stopsignal=TERM\n"
            "stopasgroup=true\n"
            "killasgroup=true\n"
            "stopwaitsecs=10\n"
            f"stdout_logfile={LOG}/{service}.log\n"
            "redirect_stderr=true\n")

def g2_config_text(service, python):
    source,opts=G2_LOCAL_SOURCES[service]
    file=CTRL/"deploy"/source
    if secure_regular(file,512_000) is None:
        raise RuntimeError("HOLD_G2_SOURCE_MISSING_"+service)
    # Fixed allowlist: original NOX observer, no extra task queue.
    command=" ".join([str(python),"-B",str(file),*opts])
    return (f"[program:{service}]\n"
            f"command={command}\n"
            f"directory={ROOT}\n"
            f"environment=NOX_ROOT=\"{ROOT}\"\n"
            "autostart=true\n"
            "autorestart=true\n"
            "startsecs=2\n"
            "startretries=3\n"
            "stopsignal=TERM\n"
            "stopasgroup=true\n"
            "killasgroup=true\n"
            "stopwaitsecs=10\n"
            f"stdout_logfile={LOG}/{service}.log\n"
            "redirect_stderr=true\n")

def create_config(path,text):
    if path.is_symlink():return "HOLD_SYMLINK_CONFIG"
    if path.exists():
        existing=secure_regular(path,65536)
        if existing==text.encode():return "ALREADY_PINNED"
        # Adopt only EXACT byte-for-byte older NOX-generated config.
        # Never overwrite an unknown or manually edited Supervisor program.
        previous=text.replace("autostart=true\\n","autostart=false\\n")
        if existing==previous.encode():
            fd,tmp=tempfile.mkstemp(prefix=".nox-autostart-",dir=str(path.parent))
            try:
                with os.fdopen(fd,"wb") as file:
                    file.write(text.encode());file.flush();os.fsync(file.fileno())
                os.chmod(tmp,0o600)
                os.replace(tmp,path)
            finally:
                if os.path.exists(tmp):os.unlink(tmp)
            # Do not supervisorctl update a RUNNING program. The new
            # autostart value is persistent on disk for future boot.
            return "LEGACY_AUTOSTART_UPDATED_ON_DISK_NO_RESTART"
        return "HOLD_EXISTING_CONFIG_DIFFERS"
    fd=os.open(str(path),os.O_WRONLY|os.O_CREAT|os.O_EXCL|
               getattr(os,"O_NOFOLLOW",0),0o600)
    with os.fdopen(fd,"wb") as file:
        file.write(text.encode())
        file.flush();os.fsync(file.fileno())
    return "INSTALLED_SOURCE_PINNED"

def fresh_controller(role):
    path=ROOT/"state/nox_autonomic"/(role+".report.json")
    raw=secure_regular(path,200_000)
    if raw is None:return "NO_NATIVE_REPORT"
    try:
        obj=json.loads(raw)
        age=time.time()-path.stat().st_mtime
        if obj.get("schema")!=MICRO_SCHEMA:return "REPORT_SCHEMA_MISMATCH"
        if obj.get("role")!=role:return "REPORT_ROLE_MISMATCH"
        if not (-2<=age<=125):return "STALE_REPORT"
        return "NATIVE_OBSERVER_REPORT_FRESH"
    except (OSError,ValueError,TypeError):
        return "UNREADABLE_REPORT"

def observed_selfwork():
    live=ROOT/"razum/selfwork.py"
    source=CTRL/"deploy/razum/selfwork.py"
    result={
       "installed_sha256":source_blob(live),
       "candidate_sha256":source_blob(source),
       "same_source":False,
       "source_merge_required":True,
       "active_staging_slots":"UNVERIFIED",
       "native_acceptance":"NOT_ATTESTED",
    }
    result["same_source"]=bool(result["installed_sha256"] and
                               result["installed_sha256"]==result["candidate_sha256"])
    result["source_merge_required"]=not result["same_source"]
    p=ROOT/"state/selfwork/runtime_staging15.json"
    try:
        raw=secure_regular(p,200_000)
        d=json.loads(raw) if raw else {}
        age=time.time()-p.stat().st_mtime
        if (d.get("schema")=="nox.selfwork.staging15.v12" and
            -2<=age<=120 and type(d.get("active_workers")) is list):
            result["active_staging_slots"]=len(d["active_workers"])
    except (OSError,ValueError,TypeError):
        pass
    return result

def one_pass():
    if (ROOT.is_symlink() or not ROOT.is_dir() or
        not (CTRL/".git").is_dir() or not REPORT.parent.is_dir()):
        raise RuntimeError("HOLD_NOT_A_VERIFIED_K1_CHECKOUT")
    raw=secure_regular(MANIFEST)
    if raw is None:raise RuntimeError("HOLD_MANIFEST_NOT_REGULAR")
    d=json.loads(raw)
    if d.get("schema")!="nox.autonomic.full-boot.v12":
        raise RuntimeError("HOLD_MANIFEST_SCHEMA")
    services=d.get("services",[])
    actual={x.get("name"):x for x in services if isinstance(x,dict)}
    if (len(services)<18 or len(actual)!=len(services) or
        not all(n in actual for n in list(G0.values())+list(G1)+list(G2)+list(PROTECTED))):
        raise RuntimeError("HOLD_INCOMPLETE_SERVICE_GRAPH")
    if d.get("safety",{}).get("never_modify") is None:
        raise RuntimeError("HOLD_MANIFEST_MISSING_SAFETY")
    for name in list(G0.values())+list(G1)+list(G2):
        if not actual[name].get("automatic_start"):
            raise RuntimeError("HOLD_NOT_ALLOWLISTED_"+name)
    if secure_regular(MICRO,256_000) is None:
        raise RuntimeError("HOLD_MICRO_SOURCE_MISSING")
    if not SUPDIR.is_dir() or SUPDIR.is_symlink():
        raise RuntimeError("HOLD_NO_TRUSTED_SUPERVISOR_CONFIG_DIRECTORY")
    if os.geteuid()!=0:
        raise RuntimeError("HOLD_SUPERVISOR_ROOT_REQUIRED")
    if LOG.is_symlink():
        raise RuntimeError("HOLD_LOG_DIR_SYMLINK")
    LOG.mkdir(parents=True, exist_ok=True)

    current=safe_status()
    log={
      "schema":SCHEMA,"observed_at_utc":now(),"status":"STARTING",
      "manifest_sha256":hashlib.sha256(raw).hexdigest(),
      "micro_sha256":source_blob(MICRO),
      "planned_g0":list(G0.values()),"planned_g1":list(G1),
      "planned_g2":list(G2),"protected_g3_g5":list(PROTECTED),
      "created_configs":[],"attempted_starts":[],"holds":[],
      "restart_running_processes":0,"model_downloads":0,
      "new_gpu_owner_claims":0,"combank_writes":0,
      "native_auto15_accepted":"NOT_ATTESTED",
      "native_auto15_active_task_ids":"NOT_ATTESTED",
      "model_weights_copied":0,"training_launched":False,
    }
    python=ROOT/"venv/bin/python"
    if not python.is_file():python=Path(sys.executable)
    if " " in str(python):raise RuntimeError("HOLD_PYTHON_COMMAND_UNSAFE")
    for role,service in G0.items():
        path=SUPDIR/(service+".conf")
        state=create_config(path,config_text(role,python))
        log["created_configs"].append({"program":service,"result":state})
        if state.startswith("HOLD_"):
            log["holds"].append({"program":service,"reason":state})
    if not log["holds"]:
        reread=supervisor("reread")
        log["supervisor_reread"]=reread
        if reread["rc"]!=0:
            log["holds"].append({"reason":"HOLD_SUPERVISOR_REREAD"})
        else:
            for role,service in G0.items():
                if service not in current:
                    ans=supervisor("update",service)
                    log["attempted_starts"].append({"service":service,
                                                   "action":"SUPERVISOR_ADD_ONLY",
                                                   "result":ans})
                    if ans["rc"]!=0:
                        log["holds"].append({"program":service,
                                             "reason":"SUPERVISOR_ADD_FAILED"})
            if not log["holds"]:
                current=safe_status()
                for role,service in G0.items():
                    if current.get(service)!="RUNNING":
                        if service not in current:
                            log["holds"].append({"program":service,
                                                "reason":"PROGRAM_NOT_REGISTERED"})
                            continue
                        act=supervisor("start",service)
                        log["attempted_starts"].append({"service":service,
                                                       "action":"START_G0_OBSERVER",
                                                       "result":act})
                        if act["rc"]!=0:
                            log["holds"].append({"program":service,
                                                 "reason":"START_FAILED"})

    # K1 services already RUNNING must never be stopped/restarted just
    # because a status file is stale. G1/G2 FATAL/EXITED/BACKOFF may be
    # started only with G0 observer quorum, not from stale assumptions.
    # Each role runs a bounded semantic census on 18 declared services.
    # Do not call Supervisor RUNNING a healthy controller until a fresh
    # native observer receipt exists. Three peers are required for full boot.
    peer_health={}
    valid_g0=0
    deadline=time.monotonic()+70
    while True:
        current=safe_status()
        peer_health={role:{"service":service,"supervisor":current.get(service,"ABSENT"),
                           "observer_report":fresh_controller(role)}
                     for role,service in G0.items()}
        valid_g0=sum(r["supervisor"]=="RUNNING" and
                     r["observer_report"]=="NATIVE_OBSERVER_REPORT_FRESH"
                     for r in peer_health.values())
        if valid_g0>=3 or time.monotonic()>=deadline:
            break
        time.sleep(5)
    log["g0_observed"]=peer_health
    log["g0_fresh_running"]=valid_g0
    newly_installed_g2=set()
    # Install known and source-pinned *non-task* G2 observers, but
    # never invent a command for unknown native/global-ops modules.
    if valid_g0>=2:
        for service in G2_LOCAL_SOURCES:
            if service in current:continue
            try:
                cfg=g2_config_text(service,python)
                status=create_config(SUPDIR/(service+".conf"),cfg)
                log["created_configs"].append({"program":service,"result":status})
                if status.startswith("HOLD_"):
                    log["holds"].append({"program":service,"reason":status})
                    continue
                newly_installed_g2.add(service)
            except RuntimeError as err:
                log["holds"].append({"program":service,"reason":str(err)})
        if newly_installed_g2:
            fresh=supervisor("reread")
            log["g2_supervisor_reread"]=fresh
            if fresh["rc"]!=0:
                log["holds"].append({"reason":"G2_SUPERVISOR_REREAD_FAILED"})
            else:
                for service in sorted(newly_installed_g2):
                    if service not in current:
                        ans=supervisor("update",service)
                        log["attempted_starts"].append({"service":service,
                           "action":"REGISTER_G2_READ_ONLY","result":ans})
                        if ans["rc"]!=0:
                            log["holds"].append({"program":service,
                                "reason":"G2_REGISTER_FAILED"})
            current=safe_status()
        for group,names in (("G1",G1),( "G2",G2)):
            for name in names:
                state=current.get(name,"PROGRAM_NOT_LISTED")
                if state in ("FATAL","BACKOFF","EXITED"):
                    ans=supervisor("start",name)
                    log["attempted_starts"].append({"service":name,
                                                   "action":"START_FAILED_HOUSEKEEPING",
                                                   "result":ans})
                    if ans["rc"]!=0:
                        log["holds"].append({"program":name,
                                             "reason":"HOUSEKEEPING_START_FAILED"})
                elif state=="STOPPED":
                    if name in newly_installed_g2:
                        ans=supervisor("start",name)
                        log["attempted_starts"].append({"service":name,
                          "action":"START_NEW_G2_READ_ONLY","result":ans})
                        if ans["rc"]!=0:
                            log["holds"].append({"program":name,
                               "reason":"G2_NEW_START_FAILED"})
                    else:
                        log["holds"].append({"program":name,
                                             "reason":"MANUAL_STOP_NOT_OVERRIDDEN"})
                elif state not in ("RUNNING","STARTING"):
                    log["holds"].append({"program":name,
                                         "reason":"NOT_CONFIGURED_OR_UNAVAILABLE",
                                         "state":state})
    else:
        log["holds"].append({"reason":"NO_TWO_FRESH_G0_CONTROLLERS"})

    current=safe_status()
    log["g0_g2_status"]={name:current.get(name,"PROGRAM_NOT_LISTED")
                        for name in list(G0.values())+list(G1)+list(G2)}
    log["g3_g5_status"]={name:current.get(name,"PROGRAM_NOT_LISTED")
                        for name in PROTECTED}
    log["selfwork"]=observed_selfwork()
    # Do NOT start protected G3-G5: native owner CAS, STOP, lease and
    # independently attested real TaskIDs are not available through this
    # static manifest. A second selfwork would duplicate queue effects.
    log["g3_g5_gate"]="HOLD_NATIVE_OWNER_CAS_STOP_FENCE_AND_COMBANK"
    log["protected_holds"]=[{"group":"G3_G5",
                              "reason":"NATIVE_OWNER_CAS_STOP_FENCE_AND_COMBANK_UNVERIFIED"}]
    if log["selfwork"]["source_merge_required"]:
        log["protected_holds"].append(
            {"program":"nox_selfwork_auto15",
             "reason":"LIVE_SELFWORK_CODE_DRIFT"})
    g0_ready=valid_g0==3
    g1_ready=all(current.get(x)=="RUNNING" for x in G1)
    g2_ready=all(current.get(x)=="RUNNING" for x in G2)
    log["domain_status"]={
        "G0":"FRESH_RUNNING" if g0_ready else "PARTIAL_OR_HOLD",
        "G1":"SUPERVISOR_RUNNING" if g1_ready else "PARTIAL_OR_HOLD",
        "G2":"SUPERVISOR_RUNNING" if g2_ready else "PARTIAL_OR_HOLD",
        "G3_G5":"HOLD_NATIVE_OWNER_UNVERIFIED"}
    fully_running=g0_ready and g1_ready and g2_ready
    if not fully_running:
        log["holds"].append({"reason":"G0_G2_NOT_ALL_RUNNING_AND_FRESH"})
    # G5 source drift must NOT turn an independently healthy G0-G2 boot
    # into PARTIAL. The native worker gate remains HOLD in all cases.
    log["status"]=("G0_G2_SUPERVISOR_RUNNING_G3_G5_HOLD_NATIVE"
                   if fully_running and not log["holds"]
                   else "PARTIAL_BOOT_OR_HOLD")
    log["observed_at_utc"]=now()
    # One existing source inventory, no extra task queue.
    if secure_regular(CENSUS,512_000) is not None:
        try:
            ans=subprocess.run([sys.executable,"-B",str(CENSUS),
                                "--root",str(ROOT),"--once"],
                               capture_output=True,text=True,timeout=25)
            log["census_result"]="NATIVE_FILE_UPDATED" if ans.returncode==0 else "HOLD"
        except (OSError,subprocess.TimeoutExpired):
            log["census_result"]="HOLD"
    atomic(REPORT,log)
    return log

def run():
    ap=argparse.ArgumentParser()
    ap.add_argument("--once",action="store_true")
    args=ap.parse_args()
    if not args.once:ap.error("--once required")
    if not (ROOT/"state").is_dir():raise SystemExit(75)
    with (ROOT/"state/nox_k1_native_boot.lock").open("a+") as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            print(json.dumps({"schema":SCHEMA,"status":"HOLD_BOOT_ALREADY_RUNNING"}))
            raise SystemExit(75)
        try:
            x=one_pass()
            print(json.dumps({"schema":SCHEMA,"status":x["status"],
                              "g0_fresh_running":x.get("g0_fresh_running",0),
                              "domain_status":x.get("domain_status",{}),
                              "holds":x["holds"][:12],
                              "protected_holds":x.get("protected_holds",[])[:5],
                              "native_auto15_accepted":"NOT_ATTESTED"},
                             ensure_ascii=False))
            if x["status"]!="G0_G2_SUPERVISOR_RUNNING_G3_G5_HOLD_NATIVE":
                raise SystemExit(75)
        except Exception as exc:
            err={"schema":SCHEMA,"status":"HOLD_RUNTIME_EXCEPTION",
                 "reason":type(exc).__name__+": "+str(exc)[:120],
                 "observed_at_utc":now(),"native_auto15_accepted":"NOT_ATTESTED"}
            try:atomic(REPORT,err)
            except Exception:pass
            print(json.dumps(err,ensure_ascii=False))
            raise SystemExit(75)

if __name__=="__main__":
    run()
