#!/usr/bin/env python3
"""NOX K1 physical 15-process observer fleet v12.6 (original first-party code).

Fifteen REAL OS processes perform DIFFERENT useful CPU/I/O observations
continuously. This is NOT a second task scheduler, native AUTO15 production
claim, language-model inference, self-modifying code, or COMBANK acceptance.

The incumbent native owner alone may issue production TaskID/lease/fence/STOP
grants. Until its trusted adapter is bound, the production gate remains HOLD.
No model weights, secrets, memory data, TaskID contents, or backup copies move.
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
import signal
import stat
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

ROOT=Path("/workspace/nox")
CHECKOUT=ROOT/"control_repo"
SCRIPT=CHECKOUT/"deploy/nox_auto15_physical_observers_v12.py"
STATE=ROOT/"state/nox_auto15_physical"
REPORTS=ROOT/"control_reports"
BOOT=REPORTS/"nox_auto15_physical_boot_v12.json"
SUPDIR=Path("/etc/supervisor/conf.d")
SCHEMA="nox.auto15.physical.observers.v12.6"
ROLES={
    "01":"SUPERVISOR_PROCESSES",
    "02":"CANONICAL_TASK_COUNTS",
    "03":"TASK_DEPENDENCIES",
    "04":"MODEL_REGISTRY",
    "05":"GPU_TELEMETRY",
    "06":"RAM_CGROUP",
    "07":"DISK_RESERVE",
    "08":"OWNER_ATTESTATION",
    "09":"STOP_EPOCH",
    "10":"COMBANK_EXISTENCE",
    "11":"S03_MEMORY_SERVICE",
    "12":"STAGING_ARTIFACTS",
    "13":"SELFWORK_SOURCE_DRIFT",
    "14":"CODER_ROUTE_HEALTH",
    "15":"CONTROL_AND_REPORTS",
}
MAX_JSON=12*1024*1024
MIN_BOOT_RAM_GB=0.9
MIN_BOOT_DISK_GB=3.0
INTERVAL=40

def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat()

def atomic(path,record):
    if path.is_symlink() or path.parent.is_symlink() or not path.parent.is_dir():
        raise RuntimeError("HOLD_OUTPUT_PATH")
    fd,tmp=tempfile.mkstemp(prefix=".nox15obs-",dir=str(path.parent))
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(record,f,sort_keys=True,ensure_ascii=False,allow_nan=False)
            f.write("\n");f.flush();os.fsync(f.fileno())
        os.chmod(tmp,0o600);os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def safe_json(path,limit=MAX_JSON):
    try:
        if path.is_symlink():return None
        fd=os.open(str(path),os.O_RDONLY|os.O_NONBLOCK|getattr(os,"O_NOFOLLOW",0))
        with os.fdopen(fd,"rb") as f:
            st=os.fstat(f.fileno())
            if not stat.S_ISREG(st.st_mode) or st.st_size>limit:return None
            raw=f.read(limit+1)
        return json.loads(raw) if len(raw)<=limit else None
    except (OSError,ValueError,TypeError):
        return None

def fmeta(path):
    try:
        st=path.lstat()
        if not stat.S_ISREG(st.st_mode):return {"kind":"NONREGULAR"}
        return {"kind":"REGULAR","bytes":st.st_size,
                "age_s":round(max(0,time.time()-st.st_mtime))}
    except OSError:
        return {"kind":"ABSENT"}

def headroom_gb():
    vals=[]
    try:
        m=(Path("/sys/fs/cgroup")/"memory.max").read_text().strip()
        n=int((Path("/sys/fs/cgroup")/"memory.current").read_text().strip())
        if m!="max":vals.append(max(0,(int(m)-n)/1024**3))
    except (OSError,ValueError):
        pass
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                vals.append(int(line.split()[1])*1024/1024**3);break
    except (OSError,ValueError,IndexError):
        pass
    return min(vals) if vals else None

def disk_gb():
    return shutil.disk_usage(ROOT).free/1024**3

def bounded_exec(args,timeout=5):
    try:
        p=subprocess.run(args,capture_output=True,text=True,timeout=timeout,
                         stdin=subprocess.DEVNULL,check=False)
        return {"rc":p.returncode,"text":p.stdout[:28000]}
    except (OSError,subprocess.TimeoutExpired):
        return {"rc":null_rc(),"text":""}

def null_rc():
    return -1

def probe_supervisor():
    q=bounded_exec(["supervisorctl","status"],timeout=8)
    if q["rc"]!=0:return {"state":"HOLD_NO_SUPERVISOR"}
    counts={}
    for line in q["text"].splitlines():
        p=line.split()
        if len(p)<2:continue
        key=p[1]
        if key in ("RUNNING","FATAL","BACKOFF","STOPPED","EXITED","STARTING"):
            counts[key]=counts.get(key,0)+1
    return {"state":"OBSERVED","states":counts}

def task_rows(doc):
    if type(doc) is list:return doc
    if type(doc) is dict:
        for k in ("tasks","items","records","entries","open","zadachi_open"):
            if type(doc.get(k)) is list:return doc[k]
    return None

def probe_tasks():
    obj=safe_json(ROOT/"state/tasks/UNIFIED_TASKS.json")
    rows=task_rows(obj)
    if rows is None:return {"state":"HOLD_CANONICAL_SCHEMA_OR_FILE"}
    counts={}
    for item in rows[:50000]:
        if not isinstance(item,dict):continue
        v=str(item.get("status",item.get("state","UNKNOWN")))[:45]
        counts[v]=counts.get(v,0)+1
    return {"state":"OBSERVED","rows_counted":len(rows),
            "status_counts":dict(sorted(counts.items())[:30]),
            "ready_from_native_owner":"NOT_ATTESTED"}

def probe_dependencies():
    obj=safe_json(ROOT/"state/nox_work.json",4*1024*1024)
    rows=task_rows(obj)
    if rows is None:return {"state":"HOLD_NO_WORK_INPUT"}
    unresolved=0
    with_deps=0
    for item in rows[:3000]:
        if not isinstance(item,dict):continue
        deps=item.get("dependencies",item.get("depends_on",[]))
        if isinstance(deps,list):
            with_deps+=bool(deps)
            unresolved+=sum(1 for x in deps if isinstance(x,dict)
                            and x.get("status") not in ("done","verified_done","READY"))
    return {"state":"OBSERVED","work_input_records":len(rows),
            "with_dependencies":with_deps,
            "explicitly_unclosed_dependency_entries":unresolved,
            "ready_verified":False}

def probe_models():
    rows=safe_json(CHECKOUT/"deploy/model_map.json",4*1024*1024)
    if type(rows) is not list:return {"state":"HOLD_MODEL_REGISTRY"}
    registered=0;dirs=0;absent=0
    for item in rows[:200]:
        if not isinstance(item,dict):continue
        raw=item.get("path")
        if type(raw) is not str:continue
        p=Path(raw)
        if p.is_absolute():continue
        if ".." in p.parts:continue
        target=ROOT/p
        registered+=1
        if target.is_dir() and not target.is_symlink():dirs+=1
        else:absent+=1
    return {"state":"OBSERVED","model_registry_entries":len(rows),
            "valid_relative_entries":registered,"directories_present":dirs,
            "paths_missing":absent,"weights_sha_verified":False}

def probe_gpu():
    r=bounded_exec(["nvidia-smi","--query-gpu=memory.used,memory.total,utilization.gpu",
                    "--format=csv,noheader,nounits"],6)
    if r["rc"]!=0:return {"state":"HOLD_GPU_UNAVAILABLE"}
    samples=[]
    for line in r["text"].splitlines()[:8]:
        try:
            a,b,c=[int(v.strip()) for v in line.split(",")[:3]]
            samples.append({"used_mib":a,"total_mib":b,"utilization_pct":c})
        except (ValueError,IndexError):continue
    return {"state":"OBSERVED" if samples else "HOLD_GPU_FORMAT",
            "cards":samples}

def probe_ram():
    value=headroom_gb()
    return {"state":"OBSERVED" if value is not None else "HOLD_RAM_UNKNOWN",
            "available_gib":round(value,3) if value is not None else None}

def probe_disk():
    u=shutil.disk_usage(ROOT)
    return {"state":"OBSERVED","free_gib":round(u.free/1024**3,3),
            "total_gib":round(u.total/1024**3,3)}

def probe_owner():
    owner=ROOT/"ops/nox_native_owner_port_v12.py"
    manifest=ROOT/"state/nox_owner_auto15_binding.json"
    cfg=safe_json(manifest,32768)
    return {"state":"OBSERVED","owner_port":fmeta(owner),
            "binding_manifest":fmeta(manifest),
            "binding_schema_matches":isinstance(cfg,dict) and
                    cfg.get("schema")=="nox.owner-auto15-binding.v12",
            "native_owner_verified":False,
            "grant_not_assumed_from_json":True}

def probe_stop():
    # Missing a STOP file is UNKNOWN, NEVER an inactive STOP assertion.
    candidates=["state/nox_stop.json","state/stop_epoch.json",
                "state/nox_owner_auto15_binding.json"]
    return {"state":"OBSERVED","file_metadata":{
         p:fmeta(ROOT/p) for p in candidates},
         "stop_epoch_verified":False,"stop_inactive":"NOT_ATTESTED"}

def probe_combank():
    p=Path("/var/lib/nox-kombank-v10e/accepted.sqlite3")
    return {"state":"OBSERVED","incumbent_database":fmeta(p),
            "new_production_acceptance":"NOT_ATTESTED","database_modified":False}

def probe_s03():
    paths=("state/s03","state/nox_memory","state/nox_global_derived_self_view_v12.json",
           "control_reports/nox_metacognition_v12.json")
    return {"state":"OBSERVED","sources":{x:fmeta(ROOT/x) for x in paths},
            "authorized_replay_verified":False,
            "no_memory_contents_read":True}

def probe_artifacts():
    out=ROOT/"state/selfwork/out"
    if not out.is_dir() or out.is_symlink():return {"state":"HOLD_NO_STAGING"}
    dirs=0;ready=0;invalid=0
    try:
        for x in out.iterdir():
            if dirs>=250:break
            if not x.is_dir() or x.is_symlink():continue
            dirs+=1
            r=safe_json(x/"MANIFEST.json",32768)
            if isinstance(r,dict) and r.get("status")=="ready_for_review":ready+=1
            elif r is None:invalid+=1
    except OSError:return {"state":"HOLD_STAGING_UNREADABLE"}
    return {"state":"OBSERVED","sampled_staging_dirs":dirs,
            "ready_for_review_manifests":ready,"unreadable_manifests":invalid,
            "accepted_by_combank":"NOT_ATTESTED"}

def bounded_sha(path,limit=2*1024*1024):
    try:
        st=path.lstat()
        if not stat.S_ISREG(st.st_mode) or st.st_size>limit:return None
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:return None

def probe_drift():
    active=bounded_sha(ROOT/"razum/selfwork.py")
    candidate=bounded_sha(CHECKOUT/"deploy/razum/selfwork.py")
    return {"state":"OBSERVED","live_sha256":active,"candidate_sha256":candidate,
            "equal":bool(active and candidate and active==candidate),
            "source_merge_required":not(active and candidate and active==candidate)}

def probe_route():
    url="http://127.0.0.1:8813/v1/models"
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*_args,**_kwargs):return None
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    try:
        with opener.open(url,timeout=3) as response:
            status=response.status
            text_bytes=response.read(32768)
        obj=json.loads(text_bytes)
        models=len(obj.get("data",[])) if isinstance(obj,dict) and isinstance(obj.get("data"),list) else None
        return {"state":"OBSERVED" if status==200 and models is not None else "HOLD_BAD_MODEL_RESPONSE",
                "http_code":status,"advertised_models":models,
                "inference_post_verified":False}
    except (OSError,ValueError,urllib.error.URLError,TypeError):
        return {"state":"HOLD_CODER_ROUTE"}

def probe_control():
    hb=ROOT/"state/poller.hb"
    return {"state":"OBSERVED","poller_heartbeat":fmeta(hb),
            "slot600":fmeta(REPORTS/"slot600.txt"),
            "slot601":fmeta(REPORTS/"slot601.txt"),
            "slot602":fmeta(REPORTS/"slot602.txt"),
            "drive_bridge":fmeta(ROOT/"state/drive_sync.json"),
            "signed_v7":"NOT_ATTESTED"}

PROBES={
    "01":probe_supervisor,"02":probe_tasks,"03":probe_dependencies,
    "04":probe_models,"05":probe_gpu,"06":probe_ram,"07":probe_disk,
    "08":probe_owner,"09":probe_stop,"10":probe_combank,
    "11":probe_s03,"12":probe_artifacts,"13":probe_drift,
    "14":probe_route,"15":probe_control
}

def checked_root():
    if ROOT.is_symlink() or not (CHECKOUT/".git").is_dir():
        raise RuntimeError("HOLD_UNTRUSTED_NOX_ROOT")
    if REPORTS.is_symlink() or not REPORTS.is_dir():
        raise RuntimeError("HOLD_REPORT_DEST")
    if (ROOT/"state").is_symlink() or not (ROOT/"state").is_dir():
        raise RuntimeError("HOLD_STATE_DEST")

def report_path(role):
    return REPORTS/("nox_auto15_physical_observer_"+role+".json")

def worker(role):
    checked_root()
    if role not in ROLES:raise RuntimeError("HOLD_UNKNOWN_WORKER_ROLE")
    STATE.mkdir(mode=0o700,parents=False,exist_ok=True)
    lock=STATE/(role+".lock")
    if lock.is_symlink():raise RuntimeError("HOLD_LOCK_SYMLINK")
    with lock.open("a+") as handle:
        try:fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise RuntimeError("HOLD_DUPLICATE_OBSERVER")
        running=[True]
        signal.signal(signal.SIGTERM,lambda *_:running.__setitem__(0,False))
        signal.signal(signal.SIGINT,lambda *_:running.__setitem__(0,False))
        launched=time.monotonic();start_utc=utc();seq=0;prev=None
        while running[0]:
            seq+=1
            ram=headroom_gb()
            if ram is not None and ram<0.25:
                sample={"state":"HOLD_LOW_MEMORY","available_gib":round(ram,3)}
            else:
                try:sample=PROBES[role]()
                except Exception as e:
                    sample={"state":"HOLD_OBSERVER_ERROR","error_type":type(e).__name__}
            payload={
                "schema":SCHEMA,"kind":"PHYSICAL_READ_ONLY_DIAGNOSTIC_AGENT",
                "role":role,"specialty":ROLES[role],"pid":os.getpid(),
                "boot_utc":start_utc,"observed_utc":utc(),"sample_seq":seq,
                "uptime_seconds":round(time.monotonic()-launched,1),
                "state":sample.get("state","HOLD"),
                "observation":sample,"changed_since_previous":sample!=prev,
                "production_task_id":None,"production_lease":None,
                "model_tokens_generated":0,
                "combank_acceptance":"NOT_ATTESTED",
                "native_owner_claimed":False,"queue_modified":False
            }
            atomic(report_path(role),payload)
            prev=sample
            for _ in range(INTERVAL):
                if not running[0]:break
                time.sleep(1)

def sup_status():
    p=bounded_exec(["supervisorctl","status"],timeout=10)
    if p["rc"]!=0:raise RuntimeError("HOLD_SUPERVISOR_UNAVAILABLE")
    states={}
    for line in p["text"].splitlines():
        q=line.split()
        if len(q)>=2:states[q[0]]=q[1]
    return states

def sup_action(verb,name=None):
    if verb not in ("reread","update","start","status"):
        raise RuntimeError("HOLD_SUPERVISOR_VERB")
    cmd=["supervisorctl",verb]
    if name:
        if not re.fullmatch(r"nox_auto15_diag_0[1-9]|nox_auto15_diag_1[0-5]",name):
            raise RuntimeError("HOLD_SUPERVISOR_NAME")
        cmd.append(name)
    p=bounded_exec(cmd,timeout=20)
    return p["rc"]

def config_text(role,executable):
    name="nox_auto15_diag_"+role
    return (f"[program:{name}]\n"
            f"command={executable} -B {SCRIPT} --worker {role}\n"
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
            f"stdout_logfile={ROOT}/logs/{name}.log\n"
            "redirect_stderr=true\n")

def config_install(path,txt):
    if path.is_symlink():return "HOLD_CONFIG_SYMLINK"
    if path.exists():
        try:
            if path.read_bytes()==txt.encode():return "ALREADY_EXACT"
        except OSError:pass
        return "HOLD_EXISTING_CONFIG_DIFFERS"
    fd=os.open(str(path),os.O_CREAT|os.O_EXCL|os.O_WRONLY|
               getattr(os,"O_NOFOLLOW",0),0o600)
    with os.fdopen(fd,"wb") as file:
        file.write(txt.encode());file.flush();os.fsync(file.fileno())
    return "INSTALLED_EXACT"

def pid_matches(pid,role):
    if type(pid) is not int or pid<2:return False
    try:
        raw=(Path("/proc")/str(pid)/"cmdline").read_bytes()
        args=[os.fsdecode(x) for x in raw.split(b"\0") if x]
        return any(Path(x).name==SCRIPT.name for x in args[:8]) and (
            "--worker" in args and role in args)
    except OSError:
        return False

def observe_fleet():
    state=sup_status()
    found=[]
    now=time.time()
    for role in ROLES:
        name="nox_auto15_diag_"+role
        rec=safe_json(report_path(role),65536)
        if not isinstance(rec,dict):continue
        if rec.get("schema")!=SCHEMA or rec.get("role")!=role:continue
        if type(rec.get("sample_seq")) is not int or rec["sample_seq"]<2:continue
        try:age=now-report_path(role).stat().st_mtime
        except OSError:continue
        if not -3<=age<=95 or not pid_matches(rec.get("pid"),role):
            continue
        if state.get(name)!="RUNNING":continue
        found.append({"role":role,"pid":rec["pid"],
                      "seq":rec["sample_seq"],"sample_state":rec.get("state"),
                      "heartbeat_age_s":round(age,1)})
    distinct=len(set(x["pid"] for x in found))
    return found,distinct

def boot():
    checked_root()
    if os.geteuid()!=0 or not SUPDIR.is_dir() or SUPDIR.is_symlink():
        raise RuntimeError("HOLD_NEEDS_TRUSTED_SUPERVISOR")
    mem=headroom_gb()
    disk=disk_gb()
    report={"schema":SCHEMA,"observed_utc":utc(),
            "intended_physical_processes":15,
            "role_count":len(ROLES),
            "available_ram_gib":round(mem,3) if mem is not None else None,
            "free_disk_gib":round(disk,3),
            "status":"PREFLIGHT","installed":[],
            "physical_processes_verified":0,
            "native_task_claims":"NOT_ATTESTED",
            "native_15_production_running":False,
            "combank_accepted":"NOT_ATTESTED",
            "no_second_queue":True,"model_weights_duplicated":False,
            "model_inference_performed":False,
            "promoted_to_production":False}
    if mem is None or mem<MIN_BOOT_RAM_GB or disk<MIN_BOOT_DISK_GB:
        report.update(status="HOLD_RESOURCE_RESERVE")
        atomic(BOOT,report);return report
    log=ROOT/"logs"
    if log.is_symlink():raise RuntimeError("HOLD_LOG_DIR_SYMLINK")
    log.mkdir(exist_ok=True,mode=0o700)
    STATE.mkdir(exist_ok=True,mode=0o700)
    python=ROOT/"venv/bin/python"
    if not python.is_file():python=Path(sys.executable)
    if " " in str(python):raise RuntimeError("HOLD_PYTHON_COMMAND_UNSAFE")
    all_existing=sup_status()
    created=[]
    for role in ROLES:
        name="nox_auto15_diag_"+role
        path=SUPDIR/(name+".conf")
        result=config_install(path,config_text(role,python))
        report["installed"].append({"program":name,"result":result})
        if result.startswith("HOLD_"):
            report["status"]="HOLD_CONFLICT"
            atomic(BOOT,report)
            return report
        if result=="INSTALLED_EXACT":created.append(name)
    if sup_action("reread")!=0:
        report["status"]="HOLD_SUPERVISOR_REREAD"
        atomic(BOOT,report);return report
    for name in created:
        if name not in all_existing:
            if sup_action("update",name)!=0:
                report["status"]="HOLD_REGISTER_"+name
                atomic(BOOT,report);return report
    now=sup_status()
    for name in created:
        if now.get(name)=="STOPPED":
            if sup_action("start",name)!=0:
                report["status"]="HOLD_START_"+name
                atomic(BOOT,report);return report
    # Deliberately do not override an existing manually STOPPED program.
    report["status"]="WAITING_NATIVE_PHYSICAL_HEARTBEATS"
    atomic(BOOT,report)
    deadline=time.monotonic()+96
    while time.monotonic()<deadline:
        verified,distinct=observe_fleet()
        report.update(last_observed_utc=utc(),
                      physical_processes_verified=distinct,
                      verified_workers=verified,
                      observed_meaningful_samples=sum(
                          w["sample_state"]=="OBSERVED" for w in verified))
        if len(verified)==15 and distinct==15:
            report["status"]="15_PHYSICAL_DIAGNOSTIC_AGENTS_VERIFIED"
            break
        time.sleep(5)
    else:
        report["status"]="HOLD_INCOMPLETE_PHYSICAL_FLEET"
    report["native_15_production_running"]=False
    report["production_blockers"]=[
      "TRUSTED_NATIVE_OWNER_AND_CAS_STOP_FENCE_NOT_ATTESTED",
      "15_APPROVED_READY_TASKPACKETS_NOT_ATTESTED",
      "INFERENCE_GPU_CAPACITY_FOR_15_NOT_ATTESTED",
      "INDEPENDENT_REVIEW_AND_COMBANK_READBACK_NOT_ATTESTED"]
    atomic(BOOT,report)
    return report

def selftest():
    assert len(ROLES)==15 and len(set(ROLES.values()))==15
    assert len(PROBES)==15 and set(PROBES)==set(ROLES)
    assert all(re.fullmatch(r"0[1-9]|1[0-5]",x) for x in ROLES)
    assert "autostart=true\n" in config_text("01",Path("/usr/bin/python3"))
    return {"selftest":"PASS_OFFLINE_ONLY","physical_K1":"NOT_RUN",
            "native_production":"NOT_CLAIMED","subagent_roles":15}

def main():
    parser=argparse.ArgumentParser()
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--boot",action="store_true")
    group.add_argument("--worker",choices=tuple(ROLES))
    group.add_argument("--selftest",action="store_true")
    args=parser.parse_args()
    if args.selftest:
        print(json.dumps(selftest(),sort_keys=True));return
    try:
        if args.boot:
            result=boot()
            print(json.dumps(result,ensure_ascii=False,sort_keys=True))
            if result["status"]!="15_PHYSICAL_DIAGNOSTIC_AGENTS_VERIFIED":
                raise SystemExit(75)
        else:
            worker(args.worker)
    except Exception as e:
        error={"schema":SCHEMA,"observed_utc":utc(),
               "status":"HOLD_RUNTIME_ERROR","error_type":type(e).__name__,
               "production_attested":False}
        if args.boot:
            try:atomic(BOOT,error)
            except Exception:pass
        print(json.dumps(error,sort_keys=True))
        raise SystemExit(75)

if __name__=="__main__":
    main()
