#!/usr/bin/env python3
"""NOX AUTO15 v12.8: physical worker fleet + independent observability.

Fifteen separate OS processes are registered with Supervisor, each with a
unique lock, PID, boot ID and private heartbeat. They are NOT automatically
counted as fifteen production tasks. All TaskID decisions, STOP, leases,
effects, independent review and COMBANK belong to the incumbent native owner.
Production admission requires a pinned/approved owner adapter implementing
an explicit, atomic, replay-safe exact-task interface. Missing proof => HOLD.

No secondary queue, arbitrary code execution, model downloads, data deletion,
privilege changes, model-weight duplication, self-deployment or host reboot.
"""
from __future__ import annotations
import argparse
import datetime as dt
import fcntl
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import pwd
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time
import uuid

ROOT=Path("/workspace/nox")
CHECKOUT=ROOT/"control_repo"
SCRIPT=CHECKOUT/"deploy/nox_auto15_native_megafleet_v12_8.py"
INSTDIR=Path("/opt/nox-auto15-native-v12-8")
PINNED=INSTDIR/"megafleet.py"
STATE=ROOT/"state/nox_auto15_native_v12_8"
REPORTS=ROOT/"control_reports"
BOOT=REPORTS/"nox_auto15_native_megaboot_v12_8.json"
SUMMARY=REPORTS/"nox_auto15_native_fleet_v12_8.json"
SUPDIR=Path("/etc/supervisor/conf.d")
OWNER_FILE=ROOT/"ops/nox_native_owner_port_v12.py"
BINDING=ROOT/"state/nox_owner_auto15_binding.json"
SCHEMA="nox.auto15.native-fleet.v12.8"
OWNER_SCHEMA="nox.owner-auto15.v12"
ROLES=tuple(f"{i:02d}" for i in range(1,16))
REQUIRED_CAPS=("exact_select","exact_claim","idempotent_claim",
               "effect_reconciliation","exact_combank_readback","stop_epoch_fence")
REPORT_INTERVAL=15
MONITOR_INTERVAL=25
BOOT_MIN_RAM_GIB=1.5
BOOT_MIN_DISK_GIB=5.0
RECEIPT_SHA_RX=re.compile(r"^[0-9a-f]{64}$")
TASK_RX=re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$")
INFER_CAP_CPU=90.0
INFER_CAP_GPU=90.0

class Hold(Exception):
    pass

def iso():
    return dt.datetime.now(dt.timezone.utc).isoformat()

def atomic(path,obj):
    if path.is_symlink() or path.parent.is_symlink() or not path.parent.is_dir():
        raise Hold("HOLD_UNTRUSTED_REPORT_PATH")
    fd,temp=tempfile.mkstemp(prefix=".nox15native-",dir=str(path.parent))
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(obj,f,ensure_ascii=False,sort_keys=True,allow_nan=False,
                      separators=(",",":"))
            f.write("\n");f.flush();os.fsync(f.fileno())
        os.chmod(temp,0o600)
        os.replace(temp,path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)

def regular(path,limit=131072,trusted=False):
    if path.is_symlink():
        raise Hold("HOLD_SYMLINK_"+path.name)
    fd=os.open(str(path),os.O_RDONLY|getattr(os,"O_NOFOLLOW",0))
    with os.fdopen(fd,"rb") as f:
        st=os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_size>limit:
            raise Hold("HOLD_INVALID_FILE_"+path.name)
        if trusted and (st.st_mode&0o022):
            raise Hold("HOLD_TRUST_BOUNDARY_PERMISSIONS")
        raw=f.read(limit+1)
    if len(raw)>limit:raise Hold("HOLD_FILE_TOO_LARGE")
    return raw

def readjson(path,limit=131072):
    try:return json.loads(regular(path,limit))
    except (OSError,ValueError,TypeError,Hold,UnicodeError):return None

def runtime_dirs():
    for path in (ROOT,ROOT/"state",REPORTS):
        if not path.is_dir() or path.is_symlink():
            raise Hold("HOLD_K1_DIRECTORY_"+path.name)
    if not (CHECKOUT/".git").is_dir():
        raise Hold("HOLD_NO_INCUMBENT_CHECKOUT")
    if STATE.is_symlink():raise Hold("HOLD_STATE_SYMLINK")
    STATE.mkdir(mode=0o700,exist_ok=True)
    if STATE.is_symlink():raise Hold("HOLD_STATE_SYMLINK")

def worker_report(role):
    return STATE/("worker_"+role+".json")

def worker_journal(role):
    return STATE/("claim_"+role+".json")

def worker_lock(role):
    return STATE/("worker_"+role+".lock")

def gib_headroom():
    values=[]
    try:
        base=Path("/sys/fs/cgroup")
        limit=(base/"memory.max").read_text().strip()
        usage=int((base/"memory.current").read_text().strip())
        if limit!="max":values.append(max(0,(int(limit)-usage)/2**30))
    except (OSError,ValueError):pass
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                values.append(int(line.split()[1])*1024/2**30);break
    except (OSError,ValueError,IndexError):pass
    return min(values) if values else None

def disk_free():
    return shutil.disk_usage(ROOT).free/2**30

def supervisor_status():
    try:
        p=subprocess.run(["supervisorctl","status"],capture_output=True,
            text=True,timeout=12,check=False,stdin=subprocess.DEVNULL)
        if p.returncode!=0:raise Hold("HOLD_SUPERVISOR_STATUS")
        rows={}
        for line in p.stdout.splitlines():
            items=line.split()
            if len(items)>=2:rows[items[0]]=items[1]
        return rows
    except (OSError,subprocess.TimeoutExpired):
        raise Hold("HOLD_SUPERVISOR_UNAVAILABLE")

def sup_action(verb,name=None):
    if verb not in ("reread","update","start"):
        raise Hold("HOLD_SUPERVISOR_VERB")
    args=["supervisorctl",verb]
    if name:
        allowed={f"nox_auto15_exec_{r}" for r in ROLES}|{"nox_auto15_exec_monitor"}
        if name not in allowed:raise Hold("HOLD_SUPERVISOR_TARGET")
        args.append(name)
    try:
        p=subprocess.run(args,capture_output=True,text=True,timeout=22,
                         check=False,stdin=subprocess.DEVNULL)
        if p.returncode!=0:raise Hold("HOLD_SUPERVISOR_"+verb.upper())
    except (OSError,subprocess.TimeoutExpired):
        raise Hold("HOLD_SUPERVISOR_TIMEOUT_"+verb.upper())

def valid_owner():
    binding=readjson(BINDING,32768)
    if type(binding) is not dict:
        raise Hold("HOLD_TRUSTED_OWNER_BINDING_ABSENT")
    if binding.get("schema")!="nox.owner-auto15-binding.v12" or binding.get("approved") is not True:
        raise Hold("HOLD_NATIVE_OWNER_NOT_APPROVED")
    if not re.fullmatch(r"[a-f0-9]{7,40}",str(binding.get("source_commit",""))):
        raise Hold("HOLD_NATIVE_OWNER_SOURCE_REVISION")
    try:
        raw=regular(OWNER_FILE,1024*1024,trusted=True)
        regular(BINDING,32768,trusted=True)
    except OSError:
        raise Hold("HOLD_OWNER_SOURCE_MISSING")
    if binding.get("owner_port_sha256")!=hashlib.sha256(raw).hexdigest():
        raise Hold("HOLD_NATIVE_OWNER_SHA_MISMATCH")
    spec=importlib.util.spec_from_file_location("nox_auto15_trusted_owner",str(OWNER_FILE))
    if spec is None or spec.loader is None:
        raise Hold("HOLD_NATIVE_OWNER_IMPORT")
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    factory=getattr(mod,"create_owner_port",None)
    if not callable(factory):raise Hold("HOLD_NATIVE_OWNER_FACTORY")
    port=factory()
    for name in ("read_attested_snapshot","select_ready_task_exact",
                 "claim_and_start_exact","read_exact_task_outcome",
                 "lookup_attempt_exact"):
        if not callable(getattr(port,name,None)):
            raise Hold("HOLD_NATIVE_PORT_METHOD_"+name)
    return port

def pos(x):return type(x) is int and x>0
def number(x,minimum=0,maximum=None):
    return type(x) in (float,int) and math.isfinite(x) and x>=minimum and (
        maximum is None or x<=maximum)

def verify_snapshot(s,role):
    if type(s) is not dict or s.get("schema")!=OWNER_SCHEMA:
        raise Hold("HOLD_OWNER_SNAPSHOT_SCHEMA")
    for key in ("native_attested","queue_is_incumbent","owner_cas_healthy",
                "stop_healthy","s03_healthy","combank_healthy"):
        if s.get(key) is not True:raise Hold("HOLD_NATIVE_"+key.upper())
    if s.get("stop_active") is not False:
        raise Hold("HOLD_STOP_ACTIVE_OR_UNKNOWN")
    if not pos(s.get("owner_epoch")) or not pos(s.get("queue_revision")) or not pos(s.get("stop_epoch")):
        raise Hold("HOLD_UNKNOWN_OWNER_QUEUE_OR_STOP_EPOCH")
    if not number(s.get("sample_age_s"),0,30):
        raise Hold("HOLD_STALE_NATIVE_SNAPSHOT")
    caps=s.get("owner_capabilities")
    if type(caps) is not list or not set(REQUIRED_CAPS).issubset(set(c for c in caps if isinstance(c,str))):
        raise Hold("HOLD_NATIVE_OWNER_CAPABILITIES")
    for key in ("cpu_pct","gpu_pct","ram_headroom_pct","vram_headroom_pct"):
        if not number(s.get(key),0,100):
            raise Hold("HOLD_UNVERIFIED_RESOURCE_"+key)
    for key in ("free_disk_gib","chat_p95_ms","chat_baseline_p95_ms"):
        if not number(s.get(key),0):raise Hold("HOLD_RESOURCE_OR_CHAT_"+key)
    if s["chat_baseline_p95_ms"]<=0 or s["chat_p95_ms"]>s["chat_baseline_p95_ms"]*1.35:
        raise Hold("HOLD_CHAT_P95_REGRESSION")
    if s.get("chat_state")!="IDLE" or type(s.get("chat_idle_stable_pulses")) is not int or s["chat_idle_stable_pulses"]<3:
        raise Hold("HOLD_CHAT_PRIORITY")
    if s["free_disk_gib"]<5 or s["ram_headroom_pct"]<10 or s["cpu_pct"]>=90 or s["gpu_pct"]>=90:
        raise Hold("HOLD_RESOURCE_CEILING")
    leases=s.get("active_leases")
    if type(leases) is not list or len(leases)>15:
        raise Hold("HOLD_ACTIVE_LEASE_LIST")
    slots,tasks=set(),set()
    for lease in leases:
        if type(lease) is not dict or lease.get("slot_id") not in {f"AUTO-{r}" for r in ROLES}:
            raise Hold("HOLD_NATIVE_LEASE_SCHEMA")
        if lease["slot_id"] in slots or lease.get("task_id") in tasks or not TASK_RX.fullmatch(str(lease.get("task_id",""))):
            raise Hold("HOLD_DUPLICATE_OR_INVALID_LEASE")
        if not all(pos(lease.get(k)) for k in ("revision","fence","stop_epoch")):
            raise Hold("HOLD_LEASE_EPOCH_OR_FENCE")
        slots.add(lease["slot_id"]);tasks.add(lease["task_id"])
    if "AUTO-"+role in slots:raise Hold("WAIT_NATIVE_SLOT_ALREADY_LEASED")
    if s["free_disk_gib"]<10 or s["ram_headroom_pct"]<15 or s["vram_headroom_pct"]<10:
        capacity=1
    elif s["ram_headroom_pct"]<20:
        capacity=2
    elif s["ram_headroom_pct"]<30 or s["cpu_pct"]>=80 or s["gpu_pct"]>=85:
        capacity=6
    elif s["ram_headroom_pct"]<45:
        capacity=10
    else:
        capacity=15
    # Capacity is a GLOBAL bound enforced by the incumbent OwnerPort CAS.
    # Never reserve the first N *role numbers*: with capacity=6 this starves
    # DESIGN/UI/WEB (AUTO-07..15) even if AUTO-01..06 are all idle.
    # The fresh snapshot is advisory; the trusted owner must atomically
    # re-check STOP, expected queue revision and resource permit at claim.
    if len(leases)>=capacity:
        raise Hold("WAIT_NATIVE_RESOURCE_CAPACITY")
    return s

def exact_packet(packet):
    if packet is None:return None
    if type(packet) is not dict or not TASK_RX.fullmatch(str(packet.get("task_id",""))):
        raise Hold("HOLD_TASKPACKET_ID")
    if not pos(packet.get("revision")) or not RECEIPT_SHA_RX.fullmatch(str(packet.get("packet_sha256",""))):
        raise Hold("HOLD_TASKPACKET_REVISION_OR_SHA")
    for key in ("ready_verified","taskpacket_validated","handler_verified",
                "dependencies_closed","scope_approved","acceptance_criteria_executable"):
        if packet.get(key) is not True:raise Hold("HOLD_TASKPACKET_"+key.upper())
    if not RECEIPT_SHA_RX.fullmatch(str(packet.get("resource_permit_sha256",""))):
        raise Hold("HOLD_TASKPACKET_RESOURCE_PERMIT")
    return {k:packet[k] for k in ("task_id","revision","packet_sha256","resource_permit_sha256")}

def validated_ack(ack,packet,s,role,idem):
    if type(ack) is not dict or ack.get("native_started") is not True:
        return None
    if ack.get("slot_id")!="AUTO-"+role or ack.get("task_id")!=packet["task_id"]:
        return None
    if ack.get("revision")!=packet["revision"] or ack.get("packet_sha256")!=packet["packet_sha256"]:
        return None
    if ack.get("owner_epoch")!=s["owner_epoch"] or ack.get("stop_epoch")!=s["stop_epoch"]:
        return None
    if ack.get("idempotency_key")!=idem:
        return None
    if not pos(ack.get("fence")):return None
    for key in ("cas_admitted","stop_checked","taskpacket_validated",
                "inference_permit_bound","resource_budget_enforced"):
        if ack.get(key) is not True:return None
    if ack.get("resource_budget_ack")!={"cpu_pct":INFER_CAP_CPU,"gpu_pct":INFER_CAP_GPU}:
        return None
    for key in ("run_id","attempt_id","lease_id"):
        if not isinstance(ack.get(key),str) or not ack[key]:return None
    return {key:ack[key] for key in ("slot_id","task_id","revision","packet_sha256",
        "owner_epoch","stop_epoch","fence","run_id","attempt_id","lease_id","idempotency_key")}

def reconcile(port,journal):
    state=journal.get("state")
    if state=="POSSIBLE_EFFECT":
        try:
            ack=port.lookup_attempt_exact(idempotency_key=journal["idempotency_key"])
        except Exception:
            raise Hold("HOLD_ATTEMPT_LOOKUP_UNAVAILABLE")
        if type(ack) is dict and ack.get("no_effect_verified") is True and ack.get("idempotency_key")==journal["idempotency_key"]:
            return dict(journal,state="RESOLVED_NO_EFFECT",resolved_at=iso())
        # Only the incumbent owner may reconstruct a lost ACK.
        if type(ack) is dict and ack.get("native_started") is True and ack.get("idempotency_key")==journal["idempotency_key"]:
            native=validated_ack(ack,journal["packet"],journal["snapshot"],journal["role"],journal["idempotency_key"])
            if native:
                return dict(journal,state="STARTED_WAIT_READBACK",native=native)
        raise Hold("HOLD_UNKNOWN_NATIVE_EFFECT")
    if state!="STARTED_WAIT_READBACK":return journal
    native=journal.get("native")
    if type(native) is not dict:raise Hold("HOLD_JOURNAL_CORRUPT")
    try:
        result=port.read_exact_task_outcome(
            task_id=native["task_id"],revision=native["revision"],
            run_id=native["run_id"],attempt_id=native["attempt_id"],
            fence=native["fence"],owner_epoch=native["owner_epoch"],
            stop_epoch=native["stop_epoch"])
    except Exception:
        raise Hold("HOLD_OUTCOME_READBACK_UNAVAILABLE")
    if type(result) is not dict:
        raise Hold("WAIT_NATIVE_OUTCOME")
    for key in ("task_id","revision","run_id","attempt_id","fence","owner_epoch","stop_epoch"):
        if result.get(key)!=native[key]:
            raise Hold("HOLD_OUTCOME_IDENTITY_MISMATCH")
    if result.get("state")=="ACCEPTED":
        if not all(result.get(k) is True for k in ("effect_verified",
            "independent_review_verified","combank_readback_verified")):
            raise Hold("HOLD_INCOMPLETE_INDEPENDENT_ACCEPTANCE")
        for key in ("artifact_sha256","review_sha256"):
            if not RECEIPT_SHA_RX.fullmatch(str(result.get(key,""))):
                raise Hold("HOLD_ACCEPTANCE_SHA_MISSING")
        if not isinstance(result.get("combank_receipt_id"),str) or not result["combank_receipt_id"]:
            raise Hold("HOLD_COMBANK_RECEIPT_ID")
        return dict(journal,state="RESOLVED_ACCEPTED",resolved_at=iso(),
                    receipt_id=result["combank_receipt_id"],
                    artifact_sha256=result["artifact_sha256"],
                    review_sha256=result["review_sha256"])
    if result.get("state") in ("FAILED","REWORK","CANCELLED") and result.get("effect_resolved") is True and result.get("owner_lease_released") is True:
        return dict(journal,state="RESOLVED_"+result["state"],resolved_at=iso())
    if result.get("state")=="HOLD_UNKNOWN":
        raise Hold("HOLD_UNKNOWN_EFFECT_DO_NOT_REPEAT")
    raise Hold("WAIT_NATIVE_TASK_RESULT")

def work_once(role):
    port=valid_owner()
    old=readjson(worker_journal(role),32768)
    if worker_journal(role).exists() and old is None:
        raise Hold("HOLD_UNREADABLE_WORKER_JOURNAL")
    if type(old) is dict and old.get("state") in ("POSSIBLE_EFFECT","STARTED_WAIT_READBACK"):
        updated=reconcile(port,old)
        if updated!=old:atomic(worker_journal(role),updated)
        return ("NATIVE_"+updated["state"],updated.get("native"),updated.get("receipt_id"))
    s=verify_snapshot(port.read_attested_snapshot(),role)
    klass="TINY_CPU_ONLY" if s["free_disk_gib"]<15 or s["vram_headroom_pct"]<10 else "OWNER_GATED"
    candidate=port.select_ready_task_exact(
        slot_id="AUTO-"+role,owner_epoch=s["owner_epoch"],
        stop_epoch=s["stop_epoch"],queue_revision=s["queue_revision"],
        resource_class=klass)
    packet=exact_packet(candidate)
    if packet is None:return ("WAIT_NO_NATIVE_READY_PACKET",None,None)
    idem=uuid.uuid4().hex
    journal=dict(schema=SCHEMA,role=role,state="POSSIBLE_EFFECT",
        idempotency_key=idem,packet=packet,snapshot={
            "owner_epoch":s["owner_epoch"],
            "stop_epoch":s["stop_epoch"]},requested_at=iso())
    atomic(worker_journal(role),journal)
    try:
        ack=port.claim_and_start_exact(
            task_id=packet["task_id"],task_revision=packet["revision"],
            packet_sha256=packet["packet_sha256"],
            resource_permit_sha256=packet["resource_permit_sha256"],
            slot_id="AUTO-"+role,
            expected_queue_revision=s["queue_revision"],
            owner_epoch=s["owner_epoch"],stop_epoch=s["stop_epoch"],
            idempotency_key=idem,max_cpu_pct=INFER_CAP_CPU,
            max_gpu_pct=INFER_CAP_GPU,resource_class=klass)
    except Exception:
        raise Hold("HOLD_UNKNOWN_NATIVE_CLAIM_EFFECT")
    valid=validated_ack(ack,packet,s,role,idem)
    if valid is None:
        # The owner may have started work, so never retry blindly.
        raise Hold("HOLD_UNVERIFIED_NATIVE_CLAIM_EFFECT")
    journal.update(state="STARTED_WAIT_READBACK",native=valid)
    atomic(worker_journal(role),journal)
    return ("NATIVE_STARTED_WAIT_READBACK",valid,None)

def own_lock(path):
    if path.is_symlink():raise Hold("HOLD_LOCK_SYMLINK")
    fd=os.open(str(path),os.O_CREAT|os.O_RDWR|getattr(os,"O_NOFOLLOW",0),0o600)
    f=os.fdopen(fd,"a+")
    try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:
        f.close();raise Hold("HOLD_DUPLICATE_PROCESS")
    return f

def worker(role):
    runtime_dirs()
    if role not in ROLES:raise Hold("HOLD_ROLE")
    lock=own_lock(worker_lock(role))
    stopping=[False]
    signal.signal(signal.SIGTERM,lambda *_:stopping.__setitem__(0,True))
    signal.signal(signal.SIGINT,lambda *_:stopping.__setitem__(0,True))
    boot=uuid.uuid4().hex
    seq=0
    with lock:
        while not stopping[0]:
            seq+=1
            state="HOLD";reason=None;native=None;receipt=None
            ram=gib_headroom()
            try:
                if ram is None or ram<0.7 or disk_free()<5:
                    raise Hold("HOLD_LOCAL_RESOURCE_RESERVE")
                state,native,receipt=work_once(role)
            except Hold as exc:reason=str(exc)
            except (OSError,ValueError,TypeError,KeyError,ImportError):
                reason="HOLD_NATIVE_OR_FILESYSTEM_FAILURE"
            except Exception:
                reason="HOLD_UNEXPECTED_WORKER_FAILURE"
            report={"schema":SCHEMA,"kind":"PHYSICAL_NATIVE_GATED_WORKER",
                "role":role,"pid":os.getpid(),"boot_id":boot,
                "sequence":seq,"observed_at":iso(),"state":state,
                "reason":reason,"owner_claimed":bool(native),
                "native_task_id":native.get("task_id") if isinstance(native,dict) else None,
                "native_fence":native.get("fence") if isinstance(native,dict) else None,
                "combank_receipt_id":receipt,
                "production_task_accepted":bool(receipt),
                "no_second_queue":True,"model_weights_copied":0,
                "tests_claimed":False}
            try:atomic(worker_report(role),report)
            except Exception:pass
            for _ in range(REPORT_INTERVAL):
                if stopping[0]:break
                time.sleep(1)

def proc_matches(pid,role):
    if type(pid) is not int or pid<2:return False
    try:
        raw=(Path("/proc")/str(pid)/"cmdline").read_bytes()
        args=[os.fsdecode(x) for x in raw.split(b"\0") if x]
        return (str(PINNED) in args and
                "--worker" in args and role in args)
    except OSError:return False

def monitor_sample():
    states=supervisor_status()
    found=[];nonprod=[];receipt_count=0;task_ids=set()
    for role in ROLES:
        name="nox_auto15_exec_"+role
        path=worker_report(role)
        q=readjson(path,32768)
        if not isinstance(q,dict) or q.get("schema")!=SCHEMA or q.get("role")!=role:
            nonprod.append({"role":role,"reason":"NO_VALID_HEARTBEAT"});continue
        try:age=time.time()-path.stat().st_mtime
        except OSError:age=1e9
        if not -3<=age<=70 or states.get(name)!="RUNNING" or not proc_matches(q.get("pid"),role):
            nonprod.append({"role":role,"reason":"STALE_OR_NOT_RUNNING"});continue
        found.append({"role":role,"pid":q["pid"],"boot_id":q.get("boot_id"),
                      "state":q.get("state"),"reason":q.get("reason"),
                      "age_s":round(age,1)})
        if q.get("production_task_accepted") and q.get("combank_receipt_id"):
            receipt_count+=1
        if q.get("native_task_id") and q.get("state")=="NATIVE_STARTED_WAIT_READBACK":
            task_ids.add(q["native_task_id"])
    unique_pid=len({x["pid"] for x in found})
    return {"schema":SCHEMA,"observed_at":iso(),
            "intended_physical_workers":15,"physical_worker_pids_verified":unique_pid,
            "physically_running_native_gated_workers":len(found),
            "owner_started_task_ids_from_local_heartbeats":len(task_ids),
            "production_task_overlap_attested":False,
            "local_owner_receipt_claim_count":receipt_count,
            "independent_combank_full_readback":"NOT_ATTESTED_BY_MONITOR",
            "worker_states":found,"worker_holds":nonprod,
            "stop_epoch_attested":False,"host_reboot_tested":False,
            "all_15_production_tasks_accepted":False,
            "message":"PID liveness is never production acceptance"}

def monitor():
    runtime_dirs()
    lock=own_lock(STATE/"monitor.lock")
    stopping=[False]
    signal.signal(signal.SIGTERM,lambda *_:stopping.__setitem__(0,True))
    signal.signal(signal.SIGINT,lambda *_:stopping.__setitem__(0,True))
    with lock:
        while not stopping[0]:
            try:
                report=monitor_sample()
                atomic(SUMMARY,report)
                atomic(STATE/"management_status.json",report)
            except Exception:pass
            for _ in range(MONITOR_INTERVAL):
                if stopping[0]:break
                time.sleep(1)

def cfg(role,python,user):
    is_monitor=(role=="monitor")
    name=("nox_auto15_exec_monitor" if is_monitor else "nox_auto15_exec_"+role)
    mode="--monitor" if is_monitor else "--worker "+role
    return (f"[program:{name}]\n"
        f"command={python} -I -B {PINNED} {mode}\n"
        f"directory={ROOT}\n"
        f"user={user}\n"
        "autostart=true\n"
        "autorestart=true\n"
        "startsecs=3\n"
        "startretries=3\n"
        "stopsignal=TERM\n"
        "stopasgroup=true\n"
        "killasgroup=true\n"
        "stopwaitsecs=10\n"
        f"stdout_logfile={ROOT}/logs/{name}.log\n"
        "stdout_logfile_maxbytes=2MB\n"
        "stdout_logfile_backups=2\n"
        "redirect_stderr=true\n")

def install_exact(path,raw):
    if path.is_symlink():raise Hold("HOLD_CONFIG_SYMLINK")
    if path.exists():
        if regular(path,131072)==raw:return "ALREADY_EXACT"
        raise Hold("HOLD_EXISTING_CONFIG_DIFFERENT")
    fd=os.open(str(path),os.O_WRONLY|os.O_CREAT|os.O_EXCL|
               getattr(os,"O_NOFOLLOW",0),0o600)
    with os.fdopen(fd,"wb") as f:
        f.write(raw);f.flush();os.fsync(f.fileno())
    return "INSTALLED_EXACT"

def install():
    runtime_dirs()
    if os.geteuid()!=0 or not SUPDIR.is_dir() or SUPDIR.is_symlink():
        raise Hold("HOLD_TRUSTED_INSTALLER_ROOT_OR_SUPERVISOR")
    ram=gib_headroom()
    disk=disk_free()
    report={"schema":SCHEMA,"observed_at":iso(),"status":"PREFLIGHT",
        "ram_headroom_gib":round(ram,3) if ram is not None else None,
        "disk_free_gib":round(disk,3),"planned_processes":16,
        "planned_worker_processes":15,"config_actions":[],
        "tests_executed":0,"host_reboot_performed":False,
        "production_auto15_attested":False,"native_owner_attested":False,
        "combank_accepted_tasks":"NOT_ATTESTED"}
    if ram is None or ram<BOOT_MIN_RAM_GIB or disk<BOOT_MIN_DISK_GIB:
        report["status"]="HOLD_BOOT_RESOURCE_RESERVE"
        atomic(BOOT,report);return report
    if INSTDIR.is_symlink():raise Hold("HOLD_PINNED_DIR_SYMLINK")
    INSTDIR.mkdir(mode=0o755,exist_ok=True)
    blob=regular(SCRIPT,1024*1024)
    if PINNED.exists():
        if regular(PINNED,1024*1024)!=blob:raise Hold("HOLD_PINNED_RUNTIME_DIFFERENT")
    else:
        install_exact(PINNED,blob)
        os.chmod(PINNED,0o644)
    if hashlib.sha256(regular(PINNED,1024*1024)).digest()!=hashlib.sha256(blob).digest():
        raise Hold("HOLD_PINNED_SHA_MISMATCH")
    logdir=ROOT/"logs"
    if logdir.is_symlink():raise Hold("HOLD_LOG_DIR_SYMLINK")
    logdir.mkdir(mode=0o700,exist_ok=True)
    python=Path(sys.executable)
    if not python.is_absolute() or " " in str(python):
        raise Hold("HOLD_PYTHON_RUNTIME_PATH")
    user=pwd.getpwuid(os.geteuid()).pw_name
    previous=supervisor_status()
    targets=[*ROLES,"monitor"]
    created=[]
    try:
        for role in targets:
            name="nox_auto15_exec_monitor" if role=="monitor" else "nox_auto15_exec_"+role
            conf=SUPDIR/(name+".conf")
            result=install_exact(conf,cfg(role,python,user).encode("utf-8"))
            report["config_actions"].append({"program":name,"result":result})
            if result=="INSTALLED_EXACT":created.append(name)
        sup_action("reread")
        for name in created:
            if name not in previous:sup_action("update",name)
        current=supervisor_status()
        for name in created:
            if current.get(name)=="STOPPED":sup_action("start",name)
    except Hold as exc:
        report["status"]=str(exc)
        atomic(BOOT,report)
        return report
    deadline=time.monotonic()+70
    while time.monotonic()<deadline:
        try:
            sample=monitor_sample()
            report["physical_worker_pids_verified"]=sample["physical_worker_pids_verified"]
            if sample["physical_worker_pids_verified"]==15:
                report["status"]="15_NATIVE_GATED_WORKER_PIDS_VERIFIED"
                break
        except Hold:
            report["status"]="HOLD_WORKER_OBSERVATION"
        time.sleep(4)
    else:
        report["status"]="HOLD_INCOMPLETE_WORKER_FLEET"
    report["owner_runtime_gate"]="NATIVE_OWNER_EXACT_PORT_REQUIRED"
    report["production_auto15_attested"]=False
    report["COMBANK_gate"]="INDEPENDENT_NATIVE_READBACK_REQUIRED"
    report["host_boot_autostart"]="SUPERVISOR_CONFIG_SET_BUT_HOST_BOOT_UNVERIFIED"
    atomic(BOOT,report)
    return report

def once_status():
    runtime_dirs()
    try:report=monitor_sample()
    except Hold as exc:report={"schema":SCHEMA,"status":str(exc)}
    print(json.dumps(report,ensure_ascii=False,sort_keys=True))

def main():
    parser=argparse.ArgumentParser()
    choices=parser.add_mutually_exclusive_group(required=True)
    choices.add_argument("--install",action="store_true")
    choices.add_argument("--worker",choices=ROLES)
    choices.add_argument("--monitor",action="store_true")
    choices.add_argument("--status",action="store_true")
    args=parser.parse_args()
    os.umask(0o077)
    try:
        if args.worker:worker(args.worker)
        elif args.monitor:monitor()
        elif args.status:once_status()
        else:
            report=install()
            print(json.dumps(report,ensure_ascii=False,sort_keys=True))
            if report["status"]!="15_NATIVE_GATED_WORKER_PIDS_VERIFIED":
                raise SystemExit(75)
    except Hold as exc:
        result={"schema":SCHEMA,"status":str(exc),"observed_at":iso(),
                "native_production_attested":False}
        try:
            if args.install:atomic(BOOT,result)
        except Exception:pass
        print(json.dumps(result,sort_keys=True))
        raise SystemExit(75)
    except Exception as exc:
        result={"schema":SCHEMA,"status":"HOLD_RUNTIME_"+type(exc).__name__,
                "observed_at":iso(),"native_production_attested":False}
        try:
            if args.install:atomic(BOOT,result)
        except Exception:pass
        print(json.dumps(result,sort_keys=True))
        raise SystemExit(75)

if __name__=="__main__":
    main()
