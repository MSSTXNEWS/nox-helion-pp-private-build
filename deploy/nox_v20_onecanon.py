#!/usr/bin/env python3
"""NOX HELION OneCanon v20 — guarded native activation and 24/7 observation.

Reuses the existing Supervisor, 15 v12.8 workers, ONE OwnerPort/B04,
ONE GPU broker, COMBANK and S03. Does not manufacture TaskIDs, train,
delete weights, override STOP, or release model-authored code to production.
CI success, fifteen PIDs and staged C08 code are NOT accepted tasks.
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
import re
import signal
import stat
import subprocess
import sys
import tempfile
import time

SCHEMA="nox.onecanon.native-boot.v20"
ROOT=Path("/workspace/nox")
REPO=ROOT/"control_repo"
STATE=ROOT/"state"
REPORTS=ROOT/"control_reports"
WORK=STATE/"nox_onecanon_v20"
LOCK=WORK/"activate.lock"
MONITOR_LOCK=WORK/"monitor.lock"
RECEIPT=REPORTS/"NOX_V20_ONECANON_NATIVE.json"
SELF="deploy/nox_v20_onecanon.py"
PRIOR="deploy/nox_v19_oneprint.py"
V18="deploy/nox_v18_oneprint.py"
V16="deploy/nox_onemind_v16_selfcompletion.py"
GOV="deploy/nox_self_governance_v12_7.py"
META="deploy/nox_metacognition_v12.py"
AUTO="deploy/nox_v136_auto15_native_24x7.py"
FLEET="deploy/nox_auto15_native_megafleet_v12_8.py"
REG="deploy/nox_supercode_v12_contract.json"
DELIVERY="deploy/nox_auto15_private_receipt_v12.py"
PINS={
    PRIOR:"70ac7522d5cc127c7e5220647bd2d533d35ea90a",
    V18:"73522b095a2b8fa72efe32b41fca01c03f0ec4c3",
    V16:"14489148532e79771dba7047027b04b6d87e41be",
    GOV:"b1ebcc80d1912b57a51d4998024558a3734d5fd8",
    META:"9e3dac90faced175843796863d0bbc0834680410",
    AUTO:"18511bb6d3b0f5837a9412da2782e043b9ea5a17",
    FLEET:"313f798177fdb3c98781ccf0f1487635f52f4282",
    REG:"d8c0dce6d8be7173b8767b00b2b96c66a392f725",
    DELIVERY:"8cc9e2f9cbbb003d5912539717478b51df541dc2",
}
STOP=("STOP","STOP_ALL","stop.active","stop_global",
      "NOX_STOP","owner_stop.active")
SERVICES={
    "nox_onecanon_metacognition_v20": (META,("--serve","--interval","60")),
    "nox_onecanon_c05_v20": (GOV,("--serve","--interval","120")),
    "nox_onecanon_guardian_v20": (SELF,("--serve","--interval","120")),
}
BLOCKER_IDS=(
    "K1_SOURCE_RECEIPT","POLL_CUTOVER_PREACK","OWNERPORT_CAS_LEASE_STOP",
    "READY_ORIGINAL_TASKPACKET","AUTO15_15_PIDS_HEARTBEATS",
    "AUTO15_OVERLAPPING_NATIVE_TASKS","GPU_OWNER_FAIRNESS",
    "MODEL_LOADED_POST","TOOL_EFFECT_ORIGINAL_TASK",
    "INDEPENDENT_JUDGE","COMBANK_ACCEPTED_READBACK",
    "S03_POST_REBOOT_REPLAY","C05_C08_SEMANTIC_CODE_PATCH",
    "C08_SANDBOX_NEGATIVE_HOLDOUT","CANARY_AND_ROLLBACK",
    "PRIVATE_NATIVE_RECEIPT","24H_SOAK_PROVIDER_REBOOT",
    "BACKUP_PC_DISK_RESTORE","MODEL_HOT_WARM_TIER_CONFLICT",
    "ORIGINAL_TASK_1492_INDEX_INCOMPLETE",
)
class Hold(RuntimeError): pass

def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
def blob(data):
    return hashlib.sha256(data).hexdigest()
def encode(obj):
    return (json.dumps(obj,sort_keys=True,ensure_ascii=True,
                       allow_nan=False,separators=(",",":"))+"\n").encode()
def regular(path,maximum=1_000_000):
    if path.is_symlink() or not path.is_file():
        raise Hold("HOLD_NOT_REGULAR")
    fd=os.open(path,os.O_RDONLY|getattr(os,"O_NOFOLLOW",0))
    with os.fdopen(fd,"rb") as f:
        info=os.fstat(f.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size>maximum:
            raise Hold("HOLD_FILE_SIZE_OR_TYPE")
        b=f.read(maximum+1)
    if len(b)>maximum:raise Hold("HOLD_READ_LIMIT")
    return b
def readjson(path,maximum=262144):
    try:
        v=json.loads(regular(path,maximum))
        return v if type(v) is dict else None
    except (OSError,ValueError,TypeError,Hold,UnicodeError):
        return None
def atomic(path,content):
    if path.is_symlink() or path.parent.is_symlink() or not path.parent.is_dir():
        raise Hold("HOLD_UNTRUSTED_OUTPUT")
    fd,tmp=tempfile.mkstemp(prefix=".nox-v20-",dir=str(path.parent))
    try:
        with os.fdopen(fd,"wb") as w:
            w.write(content);w.flush();os.fsync(w.fileno())
        os.chmod(tmp,0o600)
        os.replace(tmp,path)
        dirfd=os.open(path.parent,os.O_RDONLY)
        try:os.fsync(dirfd)
        finally:os.close(dirfd)
    finally:
        if os.path.lexists(tmp):os.unlink(tmp)
def git(*args):
    try:
        p=subprocess.run(["git","-C",str(REPO),*args],capture_output=True,
             text=True,stdin=subprocess.DEVNULL,timeout=22,check=False,
             env=dict(os.environ,GIT_TERMINAL_PROMPT="0"))
    except (OSError,subprocess.TimeoutExpired):
        raise Hold("HOLD_GIT_EXEC") from None
    if p.returncode:raise Hold("HOLD_GIT_EXIT")
    return p.stdout.strip()
def root_proof():
    if os.geteuid()!=0:raise Hold("HOLD_NOT_K1_ROOT")
    for d in (ROOT,REPO,REPO/".git",STATE,REPORTS):
        if not d.is_dir() or d.is_symlink():
            raise Hold("HOLD_ROOT_DIR_"+d.name.upper())
    if git("symbolic-ref","--quiet","--short","HEAD")!="ops-activate":
        raise Hold("HOLD_CONTROL_BRANCH")
    for rel,expected in PINS.items():
        path=REPO/rel
        if path.is_symlink() or not path.is_file():
            raise Hold("HOLD_MISSING_PIN_"+Path(rel).name)
        if git("rev-parse","HEAD:"+rel)!=expected or \
           git("hash-object","--no-filters",str(path))!=expected:
            raise Hold("HOLD_SOURCE_DRIFT_"+Path(rel).name)
    current=REPO/SELF
    if current.is_symlink() or not current.is_file():
        raise Hold("HOLD_SELF_SOURCE")
    if git("rev-parse","HEAD:"+SELF)!=git("hash-object","--no-filters",str(current)):
        raise Hold("HOLD_SELF_DRIFT")
def trusted_module(rel, name):
    if rel not in PINS:raise Hold("HOLD_MODULE_UNPINNED")
    spec=importlib.util.spec_from_file_location(name,str(REPO/rel))
    if spec is None or spec.loader is None:
        raise Hold("HOLD_MODULE_LOADER")
    mod=importlib.util.module_from_spec(spec)
    sys.modules[name]=mod
    spec.loader.exec_module(mod)
    return mod
def stop_flags():
    return sorted(set(s for base in (ROOT,STATE) for s in STOP
                      if os.path.lexists(str(base/s))))
def resources():
    st=os.statvfs(str(ROOT))
    free=round(st.f_bavail*st.f_frsize/2**30,3)
    ram=[]
    try:
        lim=Path("/sys/fs/cgroup/memory.max").read_text().strip()
        use=int(Path("/sys/fs/cgroup/memory.current").read_text())
        if lim.isdigit():ram.append(max(0,(int(lim)-use)/2**30))
    except (OSError,ValueError):pass
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                ram.append(int(line.split()[1])/2**20);break
    except (OSError,ValueError,IndexError):pass
    m=min(ram) if ram else None
    return {"disk_free_gib":free,"ram_available_gib":round(m,3) if m is not None else None,
            "boot_admissible":free>=5 and m is not None and m>=1.5,
            "hot_download_admissible":free>=20}
def supervisory(*args):
    try:
        p=subprocess.run(["supervisorctl",*args],capture_output=True,
                         text=True,stdin=subprocess.DEVNULL,timeout=32,check=False)
    except (OSError,subprocess.TimeoutExpired):
        raise Hold("HOLD_SUPERVISOR_EXEC") from None
    if p.returncode:raise Hold("HOLD_SUPERVISOR_"+args[0].upper())
    return p.stdout
def supervisor_states():
    try:
        data=supervisory("status")
        return {parts[0]:parts[1] for l in data.splitlines()
                if len(parts:=l.split())>=2}
    except Hold:return None
def running_exact(rel,required="--serve"):
    """Detect an incumbent same-code observer before creating a duplicate."""
    name=Path(rel).name
    found=[]
    for p in Path("/proc").glob("[0-9]*/cmdline"):
        try:
            args=[os.fsdecode(a) for a in p.read_bytes().split(b"\0") if a]
            if required in args and any(a.endswith("/"+name) or a==name for a in args):
                found.append(int(p.parent.name))
        except (OSError,ValueError):continue
    return found
def service_conf(name,rel,args):
    cmd=" ".join([sys.executable,"-I","-B",str(REPO/rel),*args])
    return (f"[program:{name}]\ncommand={cmd}\n"
            f"directory={ROOT}\nuser=root\n"
            "autostart=true\nautorestart=true\nstartsecs=4\nstartretries=3\n"
            "stopsignal=TERM\nstopasgroup=true\nkillasgroup=true\n"
            "stopwaitsecs=10\numask=077\n"
            f"stdout_logfile={REPORTS}/{name}.log\n"
            "stdout_logfile_maxbytes=1MB\nstdout_logfile_backups=2\n"
            "redirect_stderr=true\n").encode()
def service_candidate(name,rel,args,states):
    if not states:raise Hold("HOLD_NO_SUPERVISOR")
    existing=running_exact(rel)
    if existing:
        return {"service":name,"state":"ATTACH_EXISTING_OBSERVER","count":len(existing)}
    location=Path("/etc/supervisor/conf.d")
    if location.is_symlink() or not location.is_dir():
        raise Hold("HOLD_SUPERVISOR_CONFIG_ROOT")
    conf=location/(name+".conf")
    if conf.is_symlink():raise Hold("HOLD_SUPERVISOR_CONFIG_SYMLINK")
    expected=service_conf(name,rel,args)
    if conf.exists():
        if regular(conf,50000)!=expected:
            raise Hold("HOLD_EXISTING_CONFIG_DIFF_"+name)
        if states.get(name)=="RUNNING":
            return {"service":name,"state":"ATTACH_MATCHED_CONFIG"}
        # An existing potentially-effectful process may be under recovery;
        # do not restart an unknown service or override its previous lease.
        return {"service":name,"state":"HOLD_EXISTING_STOPPED_CHECK_LOG"}
    # A new observer is CPU-only and cannot accept work or mutate owner.
    fd=os.open(conf,os.O_CREAT|os.O_EXCL|os.O_WRONLY|
                 getattr(os,"O_NOFOLLOW",0),0o600)
    with os.fdopen(fd,"wb") as w:
        w.write(expected);w.flush();os.fsync(w.fileno())
    reread=supervisory("reread")
    for line in reread.splitlines():
        if line.strip() and not line.startswith(name+":"):
            raise Hold("HOLD_OTHER_SUPERVISOR_PENDING")
    supervisory("update",name)
    return {"service":name,"state":"INSTALL_REQUESTED",
            "supervisor_after":supervisor_states().get(name,"UNKNOWN")}
def native_observation():
    prior=trusted_module(PRIOR,"nox20_v19")
    v18=prior.trusted_module(V18,"nox20_v18")
    obs=prior.audit(v18)
    # This is read-only. Source health is separate from task acceptance.
    return {
        "boot_id":obs.get("boot_id"),
        "physical_worker_pid_count":obs.get("physical_workers",0),
        "physical_15_verified":obs.get("physical_15_verified") is True,
        "owner_healthy":obs.get("owner_healthy") is True,
        "owner_active_leases":obs.get("owner_active_leases"),
        "supervisor_available":obs.get("supervisor") is True,
        "stop":obs.get("stop_v19") or obs.get("stop"),
        "resource_fairness":obs.get("resource_fairness") or {},
        "auto15_supervisor_running":obs.get("auto15_supervisor_running",0),
        "v18_prior_intent":obs.get("v18_intent_present") is True,
        "v19_prior_intent":obs.get("v19_intent_present") is True,
        "poller_v4_native_cutover":"NOT_ATTESTED",
        "original_task_accepted":"NOT_ATTESTED",
        "independent_combank_readback":"NOT_ATTESTED",
        "s03_restart_replay":"NOT_ATTESTED",
    }
def eligibility(p,resource):
    if p.get("stop"):return "HOLD_STOP"
    if not resource.get("boot_admissible"):return "HOLD_RESOURCES"
    if p.get("physical_15_verified"):return "ATTACH_VERIFIED_15"
    if p.get("v18_prior_intent") or p.get("v19_prior_intent"):
        return "HOLD_PREVIOUS_UNKNOWN_EFFECT"
    if not p.get("supervisor_available"):return "HOLD_SUPERVISOR"
    return "ELIGIBLE_EXISTING_AUTO15_INSTALL_ONLY"
def native_report(p,resource,actions=(),phase="OBSERVE"):
    cap=p.get("resource_fairness") or {}
    if not isinstance(cap,dict):cap={}
    return {
       "schema":SCHEMA,"observed_at":utc(),"phase":phase,
       "status":("NATIVE_15_PID_OBSERVED_PRODUCTION_NOT_ATTESTED"
                 if p.get("physical_15_verified") else "HOLD_NATIVE_15_NOT_PROVEN"),
       "boot_id":p.get("boot_id"),
       "physical_worker_pid_count":p.get("physical_worker_pid_count",0),
       "physical_15_verified":p.get("physical_15_verified") is True,
       "owner_healthy":p.get("owner_healthy") is True,
       "owner_active_leases":p.get("owner_active_leases"),
       "supervisor_available":p.get("supervisor_available") is True,
       "stop_active":bool(p.get("stop")),
       "cpu_target_pct":90,"gpu_target_pct":90,
       "cpu_admission_lane":str(cap.get("cpu_lane","HOLD_UNATTESTED"))[:60],
       "gpu_admission_lane":str(cap.get("gpu_lane","HOLD_UNATTESTED"))[:60],
       "resource":resource,
       "actions":list(actions)[:9],
       "open_gate_ids":list(BLOCKER_IDS),
       "real_task_effect":"UNVERIFIED",
       "combank_accepted":"UNVERIFIED",
       "s03_replay":"UNVERIFIED",
       "semantic_self_patch_released":False,
       "subjective_consciousness_proven":False,
       "one_owner_one_queue_one_combank_one_s03":True,
       "training_started":False,"models_deleted":0,
       "source_and_native_proofs_separate":True,
    }
def old_megaprint_once():
    try:
        q=subprocess.run([sys.executable,"-I","-B",str(REPO/PRIOR),"run"],
                         capture_output=True,text=True,timeout=310,
                         stdin=subprocess.DEVNULL,check=False)
        return {"name":"V19_INCUMBENT_AUTO15_AND_C08_STAGE",
                "rc":q.returncode,"stdout_sha":blob(q.stdout.encode()),
                "stderr_sha":blob(q.stderr.encode())}
    except (OSError,subprocess.TimeoutExpired):
        return {"name":"V19_INCUMBENT_AUTO15_AND_C08_STAGE",
                "state":"HOLD_UNKNOWN_EFFECT_DO_NOT_REPLAY"}
def verify_personal_drive(report):
    """Optional sanitized first-party Drive receipt through prior approved OAuth."""
    helper=trusted_module(DELIVERY,"nox20_prior_approved_drive")
    remote,reason=helper.existing_personal_remote()
    if not remote:return {"state":"HOLD_"+reason,"remote_readback":False}
    st=report.get("status")
    clean={k:report.get(k) for k in (
       "schema","observed_at","status","boot_id",
       "physical_worker_pid_count","physical_15_verified",
       "owner_healthy","owner_active_leases","stop_active",
       "cpu_target_pct","gpu_target_pct","cpu_admission_lane",
       "gpu_admission_lane","semantic_self_patch_released",
       "combank_accepted","s03_replay","source_and_native_proofs_separate")}
    clean["no_private_task_data"]=True
    data=encode(clean)
    if len(data)>16_384:return {"state":"HOLD_EXPORT_SIZE","remote_readback":False}
    tag=blob(data)[:20]
    name="NOX_ONECANON_V20_NATIVE_"+tag+".json"
    remote_name=remote["remote"]+":"+name
    opts=[]
    if remote["root"]:
        if not re.fullmatch(r"[A-Za-z0-9_-]{10,128}",remote["root"]):
            return {"state":"HOLD_ROOT_ID","remote_readback":False}
        opts=["--drive-root-folder-id="+remote["root"]]
    fd,temp=tempfile.mkstemp(prefix=".nox-v20-delivery-",dir=str(REPORTS))
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(data);f.flush();os.fsync(f.fileno())
        env=dict(os.environ,RCLONE_CONFIG=remote["conf"])
        try:
            cmd=["rclone","copyto",temp,remote_name,"--no-traverse","--ignore-existing",*opts]
            done=subprocess.run(cmd,capture_output=True,timeout=75,
                               env=env,stdin=subprocess.DEVNULL)
            if done.returncode:return {"state":"HOLD_DRIVE_UPLOAD","remote_readback":False}
            echo=subprocess.run(["rclone","cat",remote_name,*opts],
                                capture_output=True,timeout=50,
                                env=env,stdin=subprocess.DEVNULL)
            if echo.returncode or echo.stdout!=data:
                return {"state":"HOLD_DRIVE_READBACK","remote_readback":False}
            return {"state":"PRIVATE_PERSONAL_DRIVE_READBACK_VERIFIED",
                    "remote_readback":True,"filename":name}
        except (OSError,subprocess.TimeoutExpired):
            return {"state":"HOLD_DRIVE_TRANSPORT","remote_readback":False}
    finally:
        if os.path.lexists(temp):os.unlink(temp)
def ensure_work():
    if WORK.is_symlink():raise Hold("HOLD_WORK_SYMLINK")
    WORK.mkdir(mode=0o700,exist_ok=True)
    if not WORK.is_dir():raise Hold("HOLD_WORK_MISSING")
def exclusive(path):
    if path.is_symlink():raise Hold("HOLD_LOCK_SYMLINK")
    fd=os.open(path,os.O_CREAT|os.O_RDWR|getattr(os,"O_NOFOLLOW",0),0o600)
    f=os.fdopen(fd,"a+")
    try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:
        f.close();raise Hold("HOLD_EXISTING_V20_ACTIVE")
    return f
def activate():
    root_proof()
    if stop_flags():raise Hold("HOLD_STOP")
    res=resources()
    if not res["boot_admissible"]:raise Hold("HOLD_RESERVE")
    ensure_work()
    with exclusive(LOCK):
        before=native_observation()
        why=eligibility(before,res)
        actions=[]
        if why=="ELIGIBLE_EXISTING_AUTO15_INSTALL_ONLY":
            actions.append(old_megaprint_once())
        else:
            actions.append({"name":"AUTO15","state":why})
        after=native_observation()
        states=supervisor_states()
        if states is None:actions.append({"name":"OBSERVERS","state":"HOLD_SUPERVISOR"})
        else:
            for name,(rel,args) in SERVICES.items():
                if stop_flags():
                    actions.append({"name":name,"state":"HOLD_STOP"});break
                try:actions.append(service_candidate(name,rel,args,states))
                except (Hold,OSError,ValueError) as err:
                    actions.append({"name":name,"state":str(err) if isinstance(err,Hold) else "HOLD_UNKNOWN"})
                states=supervisor_states()
                if states is None:break
        after=native_observation()
        report=native_report(after,resources(),actions,"NATIVE_ACTIVATION")
        report["boot_decision"]=why
        atomic(RECEIPT,encode(report))
        report["private_drive_delivery"]=verify_personal_drive(report)
        atomic(RECEIPT,encode(report))
        print(json.dumps({k:report[k] for k in (
              "schema","observed_at","status","physical_worker_pid_count",
              "owner_healthy","boot_decision","private_drive_delivery")},
              ensure_ascii=True,sort_keys=True))
        return 0 if after["physical_15_verified"] else 75
def audit(write=False):
    root_proof()
    report=native_report(native_observation(),resources(),phase="NATIVE_AUDIT")
    if write:atomic(RECEIPT,encode(report))
    return report
def serve(interval):
    root_proof()
    ensure_work()
    running=[True]
    signal.signal(signal.SIGTERM,lambda *_:running.__setitem__(0,False))
    signal.signal(signal.SIGINT,lambda *_:running.__setitem__(0,False))
    with exclusive(MONITOR_LOCK):
        while running[0]:
            try:
                status=audit(write=True)
                print(json.dumps({"schema":SCHEMA,"status":status["status"],
                      "native_pids":status["physical_worker_pid_count"],
                      "read_only_guardian":True},sort_keys=True),flush=True)
            except Exception:
                # A guard must not restart owner/COMBANK, clear STOP or fake PASS.
                print(json.dumps({"schema":SCHEMA,"status":"HOLD_GUARDIAN_AUDIT",
                      "read_only_guardian":True}),flush=True)
            for _ in range(interval):
                if not running[0]:break
                time.sleep(1)
    return 0
def selftest():
    res={"boot_admissible":True}
    p={"stop":[],"physical_15_verified":False,"supervisor_available":True,
       "v18_prior_intent":False,"v19_prior_intent":False}
    assert eligibility(p,res)=="ELIGIBLE_EXISTING_AUTO15_INSTALL_ONLY"
    p["v18_prior_intent"]=True
    assert eligibility(p,res)=="HOLD_PREVIOUS_UNKNOWN_EFFECT"
    p["physical_15_verified"]=True
    assert eligibility(p,res)=="ATTACH_VERIFIED_15"
    p["stop"]=["STOP"]
    assert eligibility(p,res)=="HOLD_STOP"
    assert eligibility(p,{"boot_admissible":False})=="HOLD_STOP"
    p["stop"]=[]
    assert eligibility(p,{"boot_admissible":False})=="HOLD_RESOURCES"
    r=native_report(p,{"disk_free_gib":10},"","SELFTEST")
    assert r["semantic_self_patch_released"] is False
    assert r["combank_accepted"]=="UNVERIFIED"
    assert len(SERVICES)==3 and len(PINS)==9 and len(set(BLOCKER_IDS))==len(BLOCKER_IDS)
    assert all(x.startswith("nox_onecanon_") for x in SERVICES)
    return {"schema":SCHEMA,"source_selftest":"PASS",
            "native_k1":"NOT_TESTED",
            "15_original_tasks_accepted":"NOT_CLAIMED",
            "semantic_self_patch_released":False}
def main(argv=None):
    cli=argparse.ArgumentParser()
    cli.add_argument("mode",choices=("selftest","audit","apply","serve"))
    cli.add_argument("--interval",type=int,default=120)
    args=cli.parse_args(argv)
    if args.mode=="selftest":
        print(json.dumps(selftest(),sort_keys=True));return 0
    if not 60<=args.interval<=3600:cli.error("interval 60..3600")
    try:
        if args.mode=="audit":
            print(json.dumps(audit(),ensure_ascii=True,sort_keys=True));return 0
        if args.mode=="apply":return activate()
        return serve(args.interval)
    except (Hold,OSError,ValueError,TypeError,KeyError) as err:
        code=str(err) if isinstance(err,Hold) else type(err).__name__
        print(json.dumps({"schema":SCHEMA,"status":"HOLD_FAIL_CLOSED",
              "reason":code[:140],"K1_FULL_PASS":False},sort_keys=True))
        return 75
if __name__=="__main__":
    raise SystemExit(main())
