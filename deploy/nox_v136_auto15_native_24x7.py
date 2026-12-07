#!/usr/bin/env python3
"""NOX HELION v13.6: one-shot startup/attestation of existing AUTO15 24/7 fleet.

Uses the incumbent pinned v12.8 native fleet and the existing Supervisor.
Fifteen REAL processes and heartbeats are verified. Production task issuance
remains exclusively with the EXISTING trusted owner/CAS/lease/fence/STOP/S03
and COMBANK; a running process is NOT accepted work.

No model download, model duplication, new queue/owner, STOP bypass, deletion,
training, reboot, global restart, or false PASS. Fail closed on unknown source.
"""
from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import pwd
import re
import stat
import subprocess
import sys
import tempfile
import time

ROOT=Path("/workspace/nox")
CHECKOUT=ROOT/"control_repo"
STATE=ROOT/"state"
REPORTS=ROOT/"control_reports"
SCRIPT=CHECKOUT/"deploy/nox_auto15_native_megafleet_v12_8.py"
PINNED=Path("/opt/nox-auto15-native-v12-8/megafleet.py")
OUT=REPORTS/"NOX_V136_AUTO15_NATIVE_24X7.json"
ATTEMPTS=STATE/"nox_v136_auto15_24x7_attempts.jsonl"
LOCK=STATE/"nox_v136_auto15_24x7.lock"
SCHEMA="nox.native.auto15-24x7.v13.6"
FLEET_SCHEMA="nox.auto15.native-fleet.v12.8"
FLEET_GIT_BLOB="313f798177fdb3c98781ccf0f1487635f52f4282"
STOP=("STOP","STOP_ALL","stop.active","stop_global","NOX_STOP","owner_stop.active")
ROLES=tuple(f"{k:02d}" for k in range(1,16))
NAMES=tuple("nox_auto15_exec_"+x for x in ROLES)
MONITOR="nox_auto15_exec_monitor"

class Hold(RuntimeError):
    pass

def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def regular(path,limit=1_000_000):
    if path.is_symlink() or not path.is_file():
        raise Hold("HOLD_NOT_A_REGULAR_FILE:"+path.name)
    fd=os.open(str(path),os.O_RDONLY|getattr(os,"O_NOFOLLOW",0))
    with os.fdopen(fd,"rb") as f:
        meta=os.fstat(f.fileno())
        if not stat.S_ISREG(meta.st_mode) or meta.st_size>limit:
            raise Hold("HOLD_FILE_KIND_OR_SIZE:"+path.name)
        data=f.read(limit+1)
    if len(data)>limit:
        raise Hold("HOLD_FILE_TOO_LARGE:"+path.name)
    return data

def atomic(path,obj):
    if path.is_symlink() or path.parent.is_symlink() or not path.parent.is_dir():
        raise Hold("HOLD_REPORT_DIRECTORY")
    fd,temp=tempfile.mkstemp(prefix=".nox-auto15v136-",dir=str(path.parent))
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(obj,f,ensure_ascii=False,sort_keys=True,allow_nan=False)
            f.write("\n");f.flush();os.fsync(f.fileno())
        os.chmod(temp,0o600);os.replace(temp,path)
    finally:
        if os.path.exists(temp):os.unlink(temp)

def append_attempt(obj):
    if ATTEMPTS.is_symlink():
        raise Hold("HOLD_ATTEMPT_JOURNAL_SYMLINK")
    row=json.dumps(obj,ensure_ascii=False,sort_keys=True,allow_nan=False)+"\n"
    fd=os.open(str(ATTEMPTS),os.O_WRONLY|os.O_CREAT|os.O_APPEND|getattr(os,"O_NOFOLLOW",0),0o600)
    with os.fdopen(fd,"a",encoding="utf-8") as f:
        f.write(row);f.flush();os.fsync(f.fileno())

def preflight():
    for path in (ROOT,CHECKOUT,STATE,REPORTS):
        if path.is_symlink() or not path.is_dir():
            raise Hold("HOLD_K1_NATIVE_DIRECTORY:"+path.name)
    if not (CHECKOUT/".git").is_dir():
        raise Hold("HOLD_K1_CONTROL_CHECKOUT")
    try:
        branch=subprocess.run(["git","-C",str(CHECKOUT),"symbolic-ref","--quiet","--short","HEAD"],
                              capture_output=True,text=True,timeout=10,stdin=subprocess.DEVNULL)
        head=subprocess.run(["git","-C",str(CHECKOUT),"rev-parse","--verify","HEAD:deploy/nox_auto15_native_megafleet_v12_8.py"],
                            capture_output=True,text=True,timeout=10,stdin=subprocess.DEVNULL)
        work=subprocess.run(["git","-C",str(CHECKOUT),"hash-object","--no-filters",str(SCRIPT)],
                            capture_output=True,text=True,timeout=10,stdin=subprocess.DEVNULL)
    except (OSError,subprocess.TimeoutExpired):
        raise Hold("HOLD_GIT_EXECUTION")
    if branch.returncode or branch.stdout.strip()!="ops-activate":
        raise Hold("HOLD_CONTROL_BRANCH")
    if head.returncode or work.returncode or head.stdout.strip()!=FLEET_GIT_BLOB or work.stdout.strip()!=FLEET_GIT_BLOB:
        raise Hold("HOLD_FLEET_SOURCE_SHA")
    raw=regular(SCRIPT)
    return {"fleet_git_blob":FLEET_GIT_BLOB,"fleet_sha256":sha(raw)}

def stop_markers():
    return [name for name in STOP if (STATE/name).exists() or (STATE/name).is_symlink()]

def resources():
    disk=os.statvfs(str(ROOT))
    free=disk.f_bavail*disk.f_frsize/2**30
    mems=[]
    try:
        cgroup=Path("/sys/fs/cgroup")
        limit=(cgroup/"memory.max").read_text().strip()
        if limit.isdigit():
            used=int((cgroup/"memory.current").read_text().strip())
            mems.append(max(0,(int(limit)-used)/2**30))
    except (OSError,ValueError):
        pass
    try:
        row=next(x for x in Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable:"))
        mems.append(int(row.split()[1])/2**20)
    except (OSError,ValueError,StopIteration,IndexError):
        pass
    return {"disk_free_gib":round(free,2),
            "ram_available_gib":round(min(mems),2) if mems else None}

def fleet_module():
    spec=importlib.util.spec_from_file_location("nox_v136_incumbent_fleet",str(SCRIPT))
    if spec is None or spec.loader is None:
        raise Hold("HOLD_FLEET_MODULE_IMPORT")
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def supervisor():
    try:
        p=subprocess.run(["supervisorctl","status"],capture_output=True,text=True,
                         timeout=12,stdin=subprocess.DEVNULL,check=False)
    except (OSError,subprocess.TimeoutExpired):
        raise Hold("HOLD_SUPERVISOR_UNAVAILABLE")
    if p.returncode:
        raise Hold("HOLD_SUPERVISOR_RC")
    states={}
    for line in p.stdout[:200_000].splitlines():
        terms=line.split()
        if len(terms)>=2:
            states[terms[0]]=terms[1]
    return states

def exact_configs(mod):
    # The existing installer owns programs. Do not rewrite unknown configs.
    if not PINNED.is_file() or PINNED.is_symlink():
        return {"exact":False,"reason":"PINNED_RUNTIME_NOT_ATTESTED"}
    if regular(PINNED)!=regular(SCRIPT):
        return {"exact":False,"reason":"PINNED_RUNTIME_SOURCE_MISMATCH"}
    if os.geteuid()!=0:
        return {"exact":False,"reason":"ROOT_REQUIRED_FOR_CFG_PROOF"}
    try:
        python=Path(sys.executable)
        user=pwd.getpwuid(os.geteuid()).pw_name
        cdir=Path("/etc/supervisor/conf.d")
        if cdir.is_symlink() or not cdir.is_dir():
            return {"exact":False,"reason":"SUPERVISOR_CONFIG_DIRECTORY"}
        for role in (*ROLES,"monitor"):
            name=MONITOR if role=="monitor" else "nox_auto15_exec_"+role
            config=cdir/(name+".conf")
            expected=mod.cfg(role,python,user).encode("utf-8")
            if regular(config,30_000)!=expected:
                return {"exact":False,"reason":"DIFFERENT_CONFIG:"+name}
    except (Hold,OSError,ValueError,TypeError):
        return {"exact":False,"reason":"CONFIG_OR_PYTHON_MISMATCH"}
    return {"exact":True,"supervisor_autostart":True,"autorestart":True,
            "host_init_boot_not_attested":True}

def sample(mod):
    result=mod.monitor_sample()   # existing exact /proc+Supervisor+heartbeat validation
    found=result.get("worker_states") or []
    all_ids={x.get("role") for x in found if isinstance(x,dict)}
    pids=[x.get("pid") for x in found if isinstance(x,dict)]
    states=supervisor()
    good=(result.get("schema")==FLEET_SCHEMA
          and result.get("physical_worker_pids_verified")==15
          and result.get("physically_running_native_gated_workers")==15
          and len(found)==15 and all_ids==set(ROLES)
          and all(type(pid) is int and pid>1 for pid in pids)
          and len(set(pids))==15
          and len(result.get("worker_holds") or [])==0
          and states.get(MONITOR)=="RUNNING"
          and all(states.get(n)=="RUNNING" for n in NAMES))
    return {"physical_15_verified":good,"running_worker_count":len(found),
            "unique_worker_pids":len(set(pids)),
            "supervisor_programs_running":sum(states.get(n)=="RUNNING" for n in (*NAMES,MONITOR)),
            "worker_observation_states":{x["role"]:str(x.get("state","UNKNOWN"))[:80] for x in found},
            "native_taskids_from_heartbeats":result.get("owner_started_task_ids_from_local_heartbeats",0),
            "independent_combank_readback":"NOT_ATTESTED",
            "supervisor_24x7_restart_policy":"NOT_ATTESTED_UNTIL_EXACT_CONFIG_PROOF",
            "physical_process_pids":pids if good else []}

def start_exact_stopped(mod):
    # Recover only STOPPED/EXITED programs with the exact incumbent source and
    # exact Supervisor config. Never restart healthy, FATAL, or unowned services.
    proof=exact_configs(mod)
    if not proof.get("exact"):
        return {"state":"HOLD_NOT_EXACT_CONFIG","reason":proof.get("reason")}
    actions=[]
    for name in (*NAMES,MONITOR):
        stop_free()
        current=supervisor()
        state=current.get(name,"ABSENT")
        if state=="RUNNING":
            continue
        if state not in ("STOPPED","EXITED"):
            actions.append({"program":name,"state":"HOLD_NOT_SAFE_TO_START:"+state})
            continue
        r=resources()
        if r["disk_free_gib"]<5 or r["ram_available_gib"] is None or r["ram_available_gib"]<1.5:
            actions.append({"program":name,"state":"HOLD_RESOURCE_RESERVE"})
            break
        try:
            p=subprocess.run(["supervisorctl","start",name],capture_output=True,
                             text=True,timeout=22,stdin=subprocess.DEVNULL,check=False)
            actions.append({"program":name,"state":"START_ATTEMPT",
                            "exit_code":p.returncode,"output_sha256":sha(p.stdout.encode())})
        except (OSError,subprocess.TimeoutExpired):
            actions.append({"program":name,"state":"HOLD_START_UNKNOWN_EFFECT"})
            break
    return {"state":"TARGETED_START_ATTEMPTED","actions":actions}


def owner(mod):
    # Only an approved trusted native owner can issue tasks. Never synthesize one.
    try:
        port=mod.valid_owner()
        snapshot=port.read_attested_snapshot()
        if type(snapshot) is not dict or snapshot.get("schema")!="nox.owner-auto15.v12":
            raise ValueError("UNTRUSTED_OWNER_SCHEMA")
        flags=("native_attested","queue_is_incumbent","owner_cas_healthy",
               "stop_healthy","s03_healthy","combank_healthy")
        if not all(snapshot.get(k) is True for k in flags):
            raise ValueError("UNHEALTHY_OWNER_COMPONENT")
        if snapshot.get("stop_active") is not False:
            raise ValueError("OWNER_STOP_ACTIVE")
        age=snapshot.get("sample_age_s")
        if type(age) not in (int,float) or not 0<=age<=30:
            raise ValueError("OWNER_STALE")
        return {"native_owner_bound":True,"native_owner_healthy":True,
                "active_leases":len(snapshot.get("active_leases") or []),
                "chat_state":str(snapshot.get("chat_state","UNKNOWN"))[:40],
                "source":"EXISTING_NATIVE_OWNER_READ_ATTESTED_SNAPSHOT"}
    except Exception as exc:
        return {"native_owner_bound":False,"native_owner_healthy":False,
                "reason":"HOLD_NATIVE_OWNER_"+type(exc).__name__}

def run_install():
    try:
        p=subprocess.run([sys.executable,"-I","-B",str(SCRIPT),"--install"],
                         cwd=str(ROOT),stdin=subprocess.DEVNULL,capture_output=True,
                         text=True,timeout=120,check=False)
        return {"attempted":True,"rc":p.returncode,"stdout_sha256":sha(p.stdout.encode()),
                "stdout_bytes":len(p.stdout)}
    except subprocess.TimeoutExpired:
        return {"attempted":True,"rc":124,"reason":"HOLD_INSTALL_TIMEOUT_POSSIBLE_EFFECT"}
    except OSError:
        return {"attempted":False,"rc":125,"reason":"HOLD_EXECUTOR_UNAVAILABLE"}

def stop_free():
    names=stop_markers()
    if names:
        raise Hold("HOLD_STOP_ACTIVE:"+",".join(names))

def diagnose(report):
    reasons=[]
    if not report["sample2"]["physical_15_verified"]:
        reasons.append({"id":"PHYSICAL_15_NOT_PROVEN","next":"Check native supervisor, pinned runtime, 16 process identities, and worker heartbeats"})
    if not report["native_owner"]["native_owner_healthy"]:
        reasons.append({"id":"OWNER_UNBOUND_OR_UNHEALTHY","next":"Inspect existing /workspace/nox/ops/nox_native_owner_port_v12.py and trusted binding; preserve CAS/STOP"})
    if report["sample2"].get("native_taskids_from_heartbeats",0)==0:
        reasons.append({"id":"NO_NATIVE_TASKS_IN_HEARTBEATS","next":"Check existing READY TaskPackets, handler grants, resource permits, GPU lease and owner snapshot"})
    reasons.append({"id":"COMBANK_INDEPENDENT_ACCEPTANCE_NOT_PROVEN",
                    "next":"Obtain exact TaskID/revision/attempt/artifact/reviewer/COMBANK receipt from incumbent owner"})
    return reasons

def selftest():
    # Offline source QA can run without a K1 mount; import only the
    # exact checked-in sibling. Native SHA pins are enforced by the slot.
    sibling=Path(__file__).with_name("nox_auto15_native_megafleet_v12_8.py")
    if sibling.is_symlink() or not sibling.is_file():
        raise Hold("HOLD_MISSING_SELFTEST_FLEET_SOURCE")
    spec=importlib.util.spec_from_file_location("nox_v136_fleet_selftest",str(sibling))
    if spec is None or spec.loader is None:
        raise Hold("HOLD_FLEET_SELFTEST_SPEC")
    source=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(source)
    cfg=source.cfg("01",Path("/usr/bin/python3"),"root")
    assert "autostart=true" in cfg and "autorestart=true" in cfg
    assert "nox_auto15_exec_01" in cfg
    assert len(ROLES)==15 and len(set(NAMES))==15
    assert set(STOP)=={"STOP","STOP_ALL","stop.active","stop_global","NOX_STOP","owner_stop.active"}
    assert "claim_and_start_exact" in regular(sibling).decode("utf-8")
    return {"schema":SCHEMA,"selftest":"PASS_SOURCE_ONLY",
            "tests":5,"K1":"NOT_PROBED"}

def main():
    parser=argparse.ArgumentParser()
    option=parser.add_mutually_exclusive_group(required=True)
    option.add_argument("--install",action="store_true")
    option.add_argument("--audit",action="store_true")
    option.add_argument("--selftest",action="store_true")
    a=parser.parse_args()
    if a.selftest:
        print(json.dumps(selftest(),sort_keys=True,ensure_ascii=False));return 0
    pre=preflight()
    if LOCK.is_symlink():
        raise Hold("HOLD_NATIVE_FLEET_LOCK_SYMLINK")
    with LOCK.open("a+") as lock:
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            raise Hold("HOLD_PARALLEL_V136_FLEET_RUN")
        report={"schema":SCHEMA,"observed_at":utc(),"mode":"INSTALL" if a.install else "AUDIT",
                "status":"HOLD","source":pre,"host_rebooted":False,
                "models_downloaded":0,"files_deleted":0,"new_owner":False,
                "new_queue":False,"full_autonomy_attested":False,
                "production_15_tasks_accepted":False,"actions":[]}
        try:
            mod=fleet_module()
            report["stop"]=stop_markers()
            report["resources_before"]=resources()
            before=None
            try: before=sample(mod)
            except Exception as exc:report["before_probe"]="UNAVAILABLE_"+type(exc).__name__
            report["sample_before"]=before
            if a.install:
                stop_free()
                if os.geteuid()!=0:
                    raise Hold("HOLD_ROOT_REQUIRED_FOR_SUPERVISOR")
                head=report["resources_before"]
                if head["disk_free_gib"]<5 or head["ram_available_gib"] is None or head["ram_available_gib"]<1.5:
                    raise Hold("HOLD_BOOT_RESOURCE_RESERVE")
                if before and before["physical_15_verified"]:
                    report["actions"].append({"kind":"ATTACH_EXISTING_FLEET","state":"ALREADY_15_RUNNING"})
                else:
                    # The existing installer is idempotent: existing differing configs -> HOLD.
                    # Unknown partial earlier effect may be reconciled by a new observation,
                    # never by deleting incumbent journal/STOP/queue.
                    append_attempt({"at":utc(),"state":"NATIVE_INSTALL_INTENT",
                                    "source_sha256":pre["fleet_sha256"],
                                    "operation":"EXISTING_AUTO15_V12_8_INSTALL"})
                    result=run_install()
                    report["actions"].append({"kind":"EXISTING_NATIVE_FLEET_INSTALL",**result})
            report["sample1"]=sample(mod)
            if a.install and not report["sample1"]["physical_15_verified"]:
                report["actions"].append({"kind":"EXACT_STOPPED_RECOVERY",
                                          **start_exact_stopped(mod)})
                time.sleep(16)   # New workers need time to write real heartbeat
            elif a.install and report["sample1"]["physical_15_verified"]:
                time.sleep(16)   # 15-second worker heartbeat interval
            report["sample2"]=sample(mod)
            report["exact_supervisor_configs"]=exact_configs(mod)
            report["native_owner"]=owner(mod)
            report["resources_after"]=resources()
            report["blockers"]=diagnose(report)
            if report["sample2"]["physical_15_verified"] and report["exact_supervisor_configs"]["exact"]:
                report["status"]="FLEET_15_PHYSICAL_RUNNING_AUTORESTART_CONFIG_VERIFIED_NOT_PRODUCTION_ACCEPTED"
            else:
                report["status"]="HOLD_PHYSICAL_15_NOT_ATTESTED"
            report["completed_at"]=utc()
            atomic(OUT,report)
            append_attempt({"at":utc(),"state":report["status"],"result_sha256":sha(regular(OUT))})
            print(json.dumps({"schema":SCHEMA,"status":report["status"],
                              "physical_15":report["sample2"]["physical_15_verified"],
                              "owner":report["native_owner"]["native_owner_healthy"],
                              "native_tasks":report["sample2"]["native_taskids_from_heartbeats"],
                              "production_15_tasks_accepted":False,
                              "report":str(OUT)},ensure_ascii=False,sort_keys=True))
            return 0 if report["sample2"]["physical_15_verified"] and report["exact_supervisor_configs"]["exact"] else 75
        except (Hold,OSError,ValueError,TypeError) as exc:
            report["status"]="HOLD"
            report["reason"]=str(exc) if isinstance(exc,Hold) else type(exc).__name__
            report["completed_at"]=utc()
            try:atomic(OUT,report)
            except Exception:pass
            print(json.dumps({"schema":SCHEMA,"status":"HOLD","reason":report["reason"],
                              "report":str(OUT)},ensure_ascii=False))
            return 75

if __name__=="__main__":
    try:sys.exit(main())
    except (Hold,OSError,TypeError,ValueError) as exc:
        print(json.dumps({"schema":SCHEMA,"status":"HOLD","reason":
                          str(exc) if isinstance(exc,Hold) else type(exc).__name__},
                         ensure_ascii=False))
        sys.exit(75)
