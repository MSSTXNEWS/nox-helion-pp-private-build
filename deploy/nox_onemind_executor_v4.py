#!/usr/bin/env python3
"""NOX OneMind555 v4 — a single native one-print reconciler and complete coverage ledger.

Installed code, 15 PIDs, 555 source candidates, and CI success are NEVER
accepted work. Uses only incumbent control poller, native v3.1 engine,
OwnerPort, COMBANK and S03. Does not create a second scheduler or GPU broker.
Do not defeat STOP/owner/fence/ACL. No cold-weight backups, ever.
"""
from __future__ import annotations
import argparse, datetime as dt, fcntl, hashlib, json, os, pathlib, re
import shutil, signal, stat, subprocess, sys, tempfile, time

SCHEMA="NOX.OneMind.NativeCoverage.v4"
ROOT=pathlib.Path("/workspace/nox")
MAP_REL="deploy/nox_onemind_remaining_v4.json"
REPORT_NAME="NOX_ONEMIND_NATIVE_COVERAGE_V4.json"
INTENT_NAME="nox_onemind_v4_intent.json"
LOG_NAME="NOX_ONEMIND_EXEC_V4.log"
V31_REPORT="NOX_ONEMIND_FULL_RECONCILE_V31.json"
V31_SCHEMA="NOX.OneMind555.K1.FullReconcile.v3.1"
PINS={
 MAP_REL:"3fc76dd06d6f245c9d25b580953ad648414ff977",
 "deploy/nox_onemind_finish_v31.py":"ab5a754af04dd61ef70122ccaa2ebe1dd12fed30",
 "deploy/nox_model_id_crosswalk_v3.json":"e95f046bb0c5c9223be10b8220afb7ec152adbbd",
 "deploy/nox_v138_unique_backup_pc_disk.py":"753d435d041aa511e5d8ed469e0e994a5569b519",
 "deploy/nox_v138_cold_weight_lifecycle.py":"fefc43e3b32f033a20a05939f1b9bea3fc3df223",
 "deploy/nox_v137_global_readback.py":"b04d38d75ffd15a4e5ed09004abcc32b81210051"}
STOP=("STOP","STOP_ALL","stop.active","stop_global","NOX_STOP","owner_stop.active")
PRIVATE_REL="nox-control/k1_megapatch_20261207"
PRIVATE_BRANCH="6e7522ea306aa64b1eacf71adec3e8ae4d179c2c"
PRIVATE_ROOT=pathlib.Path("state/nox_fullboot_exec_20261208")
PRIVATE_ORIGIN=("https://gitlab.com/s-grouptwet/nox-helion-pp-private-build",
                "https://gitlab.com/s-grouptwet/nox-helion-pp-private-build.git")
CAPS={"exec":36,"av":50,"au":71,"svc":18,"aux":13,"ch":11,
      "cpu":9,"auto":15,"dep":24,"roles":30,"research_mechanisms":555}
MAX_WAIT=4*3600+600
BACKUP_WAIT=780
class Hold(RuntimeError):pass

def utc():return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
def digest(b):return hashlib.sha256(b).hexdigest()
def getboot():
    try:
        s=pathlib.Path("/proc/sys/kernel/random/boot_id").read_text().strip()
        return s if re.fullmatch(r"[a-fA-F0-9-]{36}",s) else "UNKNOWN"
    except OSError:return "UNKNOWN"

def secure_bytes(p,cap=300_000):
    if p.is_symlink() or not p.is_file():raise Hold("FILE_MISSING_OR_SYMLINK:"+p.name)
    fd=os.open(str(p),os.O_RDONLY|getattr(os,"O_NOFOLLOW",0))
    with os.fdopen(fd,"rb") as f:
        m=os.fstat(f.fileno())
        if not stat.S_ISREG(m.st_mode) or m.st_size>cap or m.st_size<=0:
            raise Hold("FILE_KIND_OR_SIZE:"+p.name)
        data=f.read(cap+1)
    if len(data)>cap:raise Hold("FILE_CAP:"+p.name)
    return data

def obj(p,cap=300_000):
    v=json.loads(secure_bytes(p,cap))
    if type(v)!=dict:raise Hold("JSON_NOT_OBJECT:"+p.name)
    return v

def atomic(p,v):
    if p.is_symlink() or p.parent.is_symlink() or not p.parent.is_dir():
        raise Hold("OUTPUT_PATH_UNTRUSTED:"+p.name)
    fd,tmp=tempfile.mkstemp(prefix=".nox-v4-",dir=str(p.parent))
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(v,f,ensure_ascii=False,sort_keys=True,allow_nan=False)
            f.write("\n");f.flush();os.fsync(f.fileno())
        os.chmod(tmp,0o600);os.replace(tmp,p)
        dirfd=os.open(str(p.parent),os.O_RDONLY|getattr(os,"O_DIRECTORY",0))
        try:os.fsync(dirfd)
        finally:os.close(dirfd)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def process(argv,timeout=30,cwd=None):
    """Bounded process-group with no sensitive stderr in public receipts."""
    p=None
    try:
        with tempfile.TemporaryFile() as output:
            p=subprocess.Popen(argv,cwd=cwd,stdin=subprocess.DEVNULL,
                  stdout=output,stderr=subprocess.STDOUT,start_new_session=True,
                  close_fds=True)
            try:p.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                try:os.killpg(p.pid,signal.SIGTERM)
                except ProcessLookupError:pass
                try:p.wait(timeout=4)
                except subprocess.TimeoutExpired:
                    try:os.killpg(p.pid,signal.SIGKILL)
                    except ProcessLookupError:pass
                    try:p.wait(timeout=4)
                    except subprocess.TimeoutExpired:pass
                return None
            output.seek(0)
            return p.returncode,output.read(100_000).decode("utf-8","replace")
    except OSError:
        if p is not None and p.poll() is None:
            try:os.killpg(p.pid,signal.SIGTERM)
            except ProcessLookupError:pass
        return None

def git(repo,args):
    p=process(["git","-C",str(repo)]+list(args),timeout=15)
    return p[1].strip() if p and p[0]==0 else None

def source(root):
    for p in (root,root/"control_repo",root/"control_repo/.git",
              root/"state",root/"control_reports"):
        if p.is_symlink() or not p.is_dir():raise Hold("NATIVE_ROOT_NOT_VERIFIED:"+p.name)
    repo=root/"control_repo"
    if git(repo,["symbolic-ref","--quiet","--short","HEAD"])!="ops-activate":
        raise Hold("CONTROL_BRANCH_DRIFT")
    for rel,expected in PINS.items():
        path=repo/rel
        secure_bytes(path,450_000)
        if git(repo,["rev-parse","--verify","HEAD:"+rel])!=expected:
            raise Hold("SOURCE_COMMIT_PIN:"+rel)
        if git(repo,["hash-object","--no-filters",str(path)])!=expected:
            raise Hold("SOURCE_WORKTREE_PIN:"+rel)
    return repo

def manifest(repo):
    m=obj(repo/MAP_REL,400_000)
    if m.get("schema")!="NOX.ONEMIND.REMAINING.MAP.V4":
        raise Hold("MAP_SCHEMA")
    catalog_names={"ch":"channels","auto":"workers","dep":"deps",
                   "research_mechanisms":"mechanisms"}
    for key,count in CAPS.items():
        if len(m.get(catalog_names.get(key,key),[]))!=count:
            raise Hold("MAP_COUNT:"+key)
    if m.get("counts",{}).get("original_task_ids")!=4524:
        raise Hold("ORIGINAL_TASK_ID_COUNT_DRIFT")
    if m.get("counts",{}).get("model_catalog")!=91:
        raise Hold("MODEL_COUNT_DRIFT")
    if len(m.get("stages",[]))!=15:raise Hold("STAGE_COUNT")
    if any(v is not True for k,v in m.get("preserve",{}).items() if k not in ("cold_model_backups",)):
        raise Hold("CANON_INVARIANT")
    if m["preserve"].get("cold_model_backups") is not False:
        raise Hold("COLD_NO_BACKUP_INVARIANT")
    for group in ("exec","av","au","svc","aux","channels","cpu","workers","deps","roles","mechanisms"):
        names=[v["id"] for v in m[group]]
        if len(names)!=len(set(names)):raise Hold("DUPLICATE_ID:"+group)
    return m

def stopping(root):
    return [name for name in STOP if
        os.path.lexists(str(root/name)) or os.path.lexists(str(root/"state"/name))]
def safe_owner(root):
    if stopping(root):raise Hold("INTENTIONAL_STOP_ACTIVE")
    if root!=ROOT:raise Hold("ONLY_NATIVE_K1_ALLOWED")
    if os.geteuid()!=0:raise Hold("ROOT_REQUIRED")

def supervisor():
    p=process(["supervisorctl","status"],timeout=18)
    if p is None or p[0]!=0:return {}
    return {match.group(1):match.group(2) for line in p[1].splitlines()
          if (match:=re.match(r"^(\S+)\s+(RUNNING|STOPPED|EXITED|FATAL|BACKOFF|STARTING|UNKNOWN)\b",line))}
def resources(root):
    disk=shutil.disk_usage(root).free/1024**3
    memory=None
    try:
        current=int(pathlib.Path("/sys/fs/cgroup/memory.current").read_text().strip())
        maximum=pathlib.Path("/sys/fs/cgroup/memory.max").read_text().strip()
        if maximum!="max":memory=max(0,(int(maximum)-current)/1024**3)
    except (OSError,ValueError):pass
    return {"disk_free_gib":round(disk,2),"ram_available_cgroup_gib":round(memory,2) if memory is not None else None}

def native_private(root,which,argv,timeout=85):
    stage=root/PRIVATE_ROOT
    if stage.is_symlink() or not (stage/".git").is_dir():
        return {"status":"PRIVATE_SOURCE_NOT_STAGED"}
    if git(stage,["rev-parse","HEAD"])!=PRIVATE_BRANCH:
        return {"status":"PRIVATE_STAGE_SHA_UNKNOWN"}
    if git(stage,["remote","get-url","origin"]) not in PRIVATE_ORIGIN:
        return {"status":"PRIVATE_STAGE_ORIGIN_UNKNOWN"}
    path=stage/PRIVATE_REL/which
    try:secure_bytes(path,180_000)
    except Hold:return {"status":"PRIVATE_FILE_UNAVAILABLE"}
    rel=PRIVATE_REL+"/"+which
    if git(stage,["rev-parse","--verify","HEAD:"+rel])!=git(stage,["hash-object","--no-filters",str(path)]):
        return {"status":"PRIVATE_FILE_SHA_DRIFT"}
    p=process([sys.executable,"-I","-B",str(path)]+list(argv),timeout=timeout,cwd=str(root))
    if p is None:return {"status":"NATIVE_PRIVATE_TIMEOUT_UNKNOWN"}
    try:
        data=json.loads(p[1]);status=data.get("status")
        if type(data)!=dict or type(status)!=str:raise ValueError("invalid")
        return {"status":status,"rc":p[0],"schema":data.get("schema"),
          "native_permit":"NOT_AUTOGRANTED",
          "physical_worker_pid_count":data.get("physical_worker_pid_count"),
          "owner_active_lease_count":data.get("owner_active_lease_count"),
          "owner_verified_accepted_outcomes_seen":data.get("owner_verified_accepted_outcomes_seen")}
    except (ValueError,TypeError):
        return {"status":"UNTRUSTED_PRIVATE_OUTPUT","rc":p[0]}

def current_v31(root,source_digest=None):
    p=root/"control_reports"/V31_REPORT
    if not p.exists():return {"state":"NO_NATIVE_V31_REPORT"}
    try:
        info=obj(p,3_000_000)
        if (info.get("schema")!=V31_SCHEMA or info.get("phase")!="FINAL" or
            info.get("status")!="PHYSICAL_ATTEMPTS_COMPLETED_NOT_FULL_ACCEPTANCE" or
            not info.get("completed_at")):
            return {"state":"POSSIBLE_PARTIAL_NATIVE_EFFECT"}
        if source_digest is not None and info.get("release_sha256")!=source_digest:
            return {"state":"V31_SOURCE_SHA256_MISMATCH"}
        return {"state":"NATIVE_V31_ATTEMPTS_REPORTED_FINAL",
           "complete_downloads_verified":info.get("complete_downloads_verified") is True,
           "cold35":info.get("cold35_native_census") if type(info.get("cold35_native_census"))==dict else {},
           "cold_native":info.get("cold_native") if type(info.get("cold_native"))==dict else {},
           "g0_g2_running":info.get("g0_g2_running"),
           "g3_g4_running":info.get("g3_g4_running"),
           "auto15_running":info.get("auto15_running"),
           "owner_bridge":info.get("owner_bridge") if type(info.get("owner_bridge"))==dict else {},
           "unresolved":info.get("unresolved")[:150] if type(info.get("unresolved"))==list else ["BAD_UNRESOLVED_FORMAT"],
           "phase_receipts":{v.get("name"):{"rc":v.get("returned_rc"),
                           "readback":v.get("native_readback_status")}
                 for v in info.get("phases",[]) if type(v)==dict and type(v.get("name"))==str}}
    except (Hold,OSError,ValueError,TypeError):
        return {"state":"UNTRUSTED_NATIVE_V31_REPORT"}

def derive(root,m,raw):
    """No synthetic COMBANK/S03 or 555 proofs. Report every registry ID."""
    s=supervisor() if root==ROOT else {}
    runtime=raw["v31"]
    phases={x["id"]:{"purpose":x["purpose"],"state":"NATIVE_PROOF_REQUIRED"}
            for x in m["stages"]}
    phases["P00"]["state"]="NATIVE_K1_SOURCE_PINNED" if root==ROOT else "SOURCE_TEST_ONLY"
    phases["P01"]["state"]=raw.get("poller_v4",{}).get("status","POLLERV4_NATIVE_AUDIT_PENDING")
    phases["P02"]["state"]=raw.get("ownerport",{}).get("status","OWNERPORT_NATIVE_PENDING")
    if runtime.get("state")=="NATIVE_V31_ATTEMPTS_REPORTED_FINAL":
        cold=runtime.get("cold35") or {}
        phases["P03"]["state"]=("MAPPED_COLD35_CLEAR_UNVERIFIED_OTHER_PATHS"
            if cold.get("mapped_model_count")==35 and
                cold.get("models_with_weight_or_untrusted_path")==[]
            else "COLD35_PARTIAL_OR_UNKNOWN")
        phases["P04"]["state"]=("56_MODEL_MANIFESTS_REPORTED_INDEPENDENT_MATCH"
            if runtime.get("complete_downloads_verified") else "HOT_WARM56_MISSING_OR_UNVERIFIED")
        phases["P05"]["state"]=("G0_G2_SUPERVISOR_10_RUNNING_ONLY"
            if runtime.get("g0_g2_running")==10 else "FOUNDATION_NATIVE_UNKNOWN")
        phases["P06"]["state"]=("G3_G4_SUPERVISOR_7_RUNNING_ONLY"
            if runtime.get("g3_g4_running")==7 else "PROTECTED_OWNER_RESOURCE_GATE")
        phases["P07"]["state"]=("15_PIDS_ONLY_NO_PRODUCTION_ACCEPTANCE"
            if runtime.get("auto15_running")==15 else "AUTO15_NATIVE_NOT_PROVEN")
        phases["P08"]["state"]=raw.get("ownerport",{}).get("status","ORIGINAL_TASK_NATIVE_UNKNOWN")
    phases["P09"]["state"]="INDEPENDENT_COMBANK_READBACK_NOT_ATTESTED"
    phases["P10"]["state"]="S03_RESTART_REPLAY_NOT_ATTESTED"
    phases["P11"]["state"]=raw.get("backup",{}).get("status","PC_DISK_BACKUP_NOT_ATTESTED")
    phases["P12"]["state"]="24H_SOAK_PROVIDER_REBOOT_NOT_ATTESTED"
    phases["P13"]["state"]=raw.get("roles30",{}).get("status","ROLE_ROUTER_NATIVE_NOT_ATTESTED")
    phases["P14"]["state"]="555_RESEARCH_ONLY_NOT_RUNTIME_INSTALLED"
    evidence={
       "exec":{r["id"]:{"priority":r["priority"],"stage":r["stage"],
                  "state":"NATIVE_ACCEPTANCE_PENDING"} for r in m["exec"]},
       "av":{r["id"]:{"priority":r["priority"],"stage":r["phase"],
                  "state":"NATIVE_ACCEPTANCE_PENDING"} for r in m["av"]},
       "au":{r["id"]:{"priority":r["priority"],"stage":r["phase"],
                  "state":"NATIVE_ACCEPTANCE_PENDING"} for r in m["au"]}
    }
    for key,ids in (("svc","svc"),("aux","aux"),("channels","ch"),
                    ("cpu","cpu"),("workers","auto"),("deps","dep"),
                    ("roles","roles"),("mechanisms","research_mechanisms")):
        evidence[key]={"count":CAPS[ids],"native_accepted_count":0,
            "source_catalog_present":True}
    # A running Supervisor service is a physical observation, not an accepted task.
    evidence["svc"]["supervisor_running"]=sum(s.get(x["name"])=="RUNNING" for x in m["svc"])
    evidence["workers"]["supervisor_running"]=sum(s.get("nox_auto15_exec_%02d"%i)=="RUNNING" for i in range(1,16))
    blockers=[key+":"+v["state"] for key,v in phases.items()
              if key!="P00" and not v["state"].startswith("NATIVE_K1_SOURCE_PINNED")]
    return {"stages":phases,"coverage":evidence,"blockers":blockers,
            "all_36_exec_accepted":False,"all_50_av_native_closed":False,
            "all_71_au_native_closed":False,
            "555_native_handlers_accepted":0,"COMBANK_ACCEPTED":False,
            "S03_REPLAY_VERIFIED":False,"FULL_ACTIVE":False}

def census(root,m,_,private=True):
    repo=root/"control_repo"
    raw={"schema":SCHEMA,"observed_at":utc(),"host_boot_id":getboot(),
         "native_host_inferred_from_execution":root==ROOT,
         "status":"NATIVE_COVERAGE_AUDIT_ONLY_NO_FULL_ACCEPTANCE",
         "source_pins_valid":True,"disk":resources(root),"stops":stopping(root),
         "v31":current_v31(root,digest(secure_bytes(repo/"deploy/nox_onemind_finish_v31.py",80_000))),
         "ownerport":{"status":"OWNERPORT_NOT_ATTESTED"},
         "poller_v4":{"status":"POLLER_V4_NOT_NATIVE_ATTESTED"},
         "roles30":{"status":"ROLE_SOURCE_ONLY_NOT_E2E"},
         "backup":{"status":"BACKUP_NO_NATIVE_RECEIPT"}}
    if root==ROOT and private:
        raw["poller_v4"]=native_private(root,"nox_control_poll_v4.py",
             ["--root",str(root),"--audit"],45)
        raw["ownerport"]=native_private(root,"nox_auto15_exact_native_evidence_v1.py",
             ["--root",str(root),"--audit"],85)
        raw["roles30"]=native_private(root,
             "supermind/one_all/roles30v2/nox_role30_router_v2.py",["--audit"],45)
    p=root/"control_reports/NOX_V138_UNIQUE_PC_DISK_BACKUP.json"
    try:
        v=obj(p,300_000)
        if v.get("schema")!="nox.unique.backup.pc-disk.v13.8":raise Hold("BACKUP_SCHEMA")
        raw["backup"]={"status":v.get("status"),
            "pc_verified":v.get("pc_verified") is True,
            "disk_verified":v.get("disk_verified") is True,
            "decrypted_restore_tested":False}
    except (Hold,OSError,ValueError,TypeError):
        pass
    raw.update(derive(root,m,raw))
    return raw

def report(root,v):
    atomic(root/"control_reports"/REPORT_NAME,v)

def backup_once(root,record):
    safe_owner(root)
    cfg=root/"state/nox_pc_backup_v138.json"
    if cfg.is_symlink() or not cfg.is_file():
        record["backup_stage"]={"state":"OWNER_PC_BACKUP_TUNNEL_CONFIG_REQUIRED"}
        return
    info=cfg.stat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or info.st_mode&0o077:
        record["backup_stage"]={"state":"PC_CONFIG_NOT_ROOT_0600"}
        return
    attempt=root/"state/nox_oneprint_v4_backup_attempt.json"
    if attempt.is_symlink():raise Hold("BACKUP_ATTEMPT_SYMLINK")
    if attempt.exists():
        record["backup_stage"]={"state":"PREVIOUS_BACKUP_POSSIBLE_EFFECT_NO_REPLAY"}
        return
    # Effect intent must survive crashes; the old backup's own lock remains authoritative.
    fd=os.open(str(attempt),os.O_CREAT|os.O_EXCL|os.O_WRONLY|getattr(os,"O_NOFOLLOW",0),0o600)
    with os.fdopen(fd,"w") as f:
        json.dump({"schema":SCHEMA,"state":"POSSIBLE_BACKUP_EFFECT","at":utc()},f)
        f.write("\n");f.flush();os.fsync(f.fileno())
    record["backup_stage"]={"state":"POSSIBLE_EFFECT"}
    report(root,record)
    start=time.time()
    p=process([sys.executable,"-I","-B",
        str(root/"control_repo/deploy/nox_v138_unique_backup_pc_disk.py"),"--apply"],
        BACKUP_WAIT,cwd=str(root))
    receipt=root/"control_reports/NOX_V138_UNIQUE_PC_DISK_BACKUP.json"
    try:
        info=obj(receipt)
        fresh=receipt.stat().st_mtime>=start-3
        match=(info.get("schema")=="nox.unique.backup.pc-disk.v13.8" and
             info.get("status")=="BACKUP_VERIFIED_2_OF_2_ENCRYPTED" and
             info.get("pc_verified") is True and info.get("disk_verified") is True)
        record["backup_stage"]={"state":("TWO_ENCRYPTED_SHA_VERIFIED_DECRYPTED_RESTORE_PENDING"
              if p is not None and p[0]==0 and fresh and match
              else "BACKUP_PARTIAL_OR_UNKNOWN_NO_REPLAY"),
            "rc":p[0] if p else None,"receipt_fresh":fresh}
    except (Hold,OSError,ValueError,TypeError):
        record["backup_stage"]={"state":"BACKUP_UNKNOWN_OR_MISSING_RECEIPT_NO_REPLAY"}

def private_receipt(root,record):
    p=root/PRIVATE_ROOT/PRIVATE_REL/"nox_k1_private_receipt.py"
    stage=root/PRIVATE_ROOT
    if stage.is_symlink() or not (stage/".git").is_dir():
        return "PRIVATE_SOURCE_NOT_STAGED"
    if git(stage,["rev-parse","HEAD"])!=PRIVATE_BRANCH:
        return "PRIVATE_SOURCE_PIN_NOT_MATCHED"
    if git(stage,["remote","get-url","origin"]) not in PRIVATE_ORIGIN:
        return "PRIVATE_SOURCE_ORIGIN_UNKNOWN"
    try:secure_bytes(p,150_000)
    except Hold:return "PRIVATE_PUBLISHER_ABSENT"
    rel=PRIVATE_REL+"/nox_k1_private_receipt.py"
    if git(stage,["rev-parse","--verify","HEAD:"+rel])!=git(stage,["hash-object","--no-filters",str(p)]):
        return "PRIVATE_PUBLISHER_SOURCE_DRIFT"
    receipt=root/"control_reports/NOX_ONEMIND_V4_PRIVATE_SANITIZED.json"
    payload={"schema":"NOX.Core.OnePrint.v1","observed_at":utc(),
             "status":"NOX_V4_INCOMPLETE_NATIVE_NO_COMBANK_PASS",
             "source_sha":record["release_sha256"],"autostart":"NOT_ATTESTED",
             "all_64_packages_accepted":False,"aq_unresolved":36,
             "model_policy_status":"COLD35_HOT39_WARM17_SOURCE_ONLY",
             "native_started":True}
    atomic(receipt,payload)
    p=process([sys.executable,"-I","-B",str(p),
               "--checkout",str(stage),"--receipt",str(receipt)],100,cwd=str(root))
    return "PRIVATE_RECEIPT_PUBLISHED" if p and p[0]==0 else "PRIVATE_RECEIPT_NOT_VERIFIED"

def journal(root,record,phase,status):
    record["phase"]=phase
    record["state"]=status
    record["updated_at"]=utc()
    report(root,record)

def run_once(root):
    safe_owner(root)
    repo=source(root);m=manifest(repo)
    intent=obj(root/"state"/INTENT_NAME,20000)
    code_sha=digest(secure_bytes(pathlib.Path(__file__),100_000))
    if intent.get("schema")!=SCHEMA or intent.get("source_sha256")!=code_sha:
        raise Hold("RELEASE_INTENT_SOURCE_DRIFT")
    outfile=root/"control_reports"/REPORT_NAME
    if outfile.exists():raise Hold("PRIOR_V4_POSSIBLE_EFFECT_RECONCILE_ONLY")
    record=census(root,m,repo,private=True)
    record.update(status="V4_NATIVE_ATTEMPT_IN_PROGRESS_NOT_ACCEPTED",
         release_sha256=code_sha,launched_at=utc(),phase="BEGIN",
         steps=[],postflight="NOT_EXECUTED")
    journal(root,record,"P00","SOURCE_CATALOG_AND_HOST_OBSERVED")
    # Do NOT install poller v4 without its trusted root-owned approval manifest.
    record["steps"].append({"stage":"P01","state":"POLLERV4_READ_ONLY_AUDIT_ONLY"})
    journal(root,record,"P01","POLLER_CANDIDATE_AUDITED_NOT_INSTALLED")
    journal(root,record,"P03-P07","V31_EXISTING_NATIVE_ENGINE_RECONCILIATION")
    v31=root/"state/nox_onemind_full_reconcile_v31.intent.json"
    if not v31.exists():
        if (root/"control_reports"/V31_REPORT).exists():
            record["steps"].append({"stage":"P03-P07",
                "state":"V31_REPORT_WITHOUT_INTENT_UNKNOWN_NO_DISPATCH"})
            record["v31"]={"state":"POSSIBLE_OLDER_EFFECT_NEEDS_NATIVE_REVIEW"}
            journal(root,record,"P03-P07","V31_UNKNOWN_PREVIOUS_EFFECT")
        elif stopping(root):raise Hold("STOP_DURING_V31_PHASE")
        else:
            p=process([sys.executable,"-I","-B",
                      str(repo/"deploy/nox_onemind_finish_v31.py"),"--launch"],95,cwd=str(root))
            record["steps"].append({"stage":"P03-P07","state":"V31_LAUNCH_ATTEMPTED",
                    "rc":p[0] if p else None})
            journal(root,record,"P03-P07","V31_DISPATCH_OR_UNKNOWN_NO_REPLAY")
    else:
        record["steps"].append({"stage":"P03-P07","state":"EXISTING_V31_INTENT_NO_REDISPATCH"})
    start=time.monotonic()
    v31_sha=digest(secure_bytes(repo/"deploy/nox_onemind_finish_v31.py",80_000))
    native={"state":"NO_NATIVE_V31_REPORT"}
    while time.monotonic()-start<MAX_WAIT:
        if record.get("v31",{}).get("state")=="POSSIBLE_OLDER_EFFECT_NEEDS_NATIVE_REVIEW":
            native=record["v31"];break
        native=current_v31(root,v31_sha)
        if native["state"]=="NATIVE_V31_ATTEMPTS_REPORTED_FINAL":break
        if native["state"] not in ("NO_NATIVE_V31_REPORT",):
            break
        if stopping(root):break
        time.sleep(20)
    record["v31"]=native
    journal(root,record,"P07","V31_NATIVE_PHASE_RECONCILED_NOT_COMBANK_PASS")
    # Backup unique state independently; never weight files and never retry an
    # unknown backup attempt. PC tunnel config is owned by the user.
    if native["state"]=="NATIVE_V31_ATTEMPTS_REPORTED_FINAL" and not stopping(root):
        try:backup_once(root,record)
        except (Hold,OSError,ValueError,TypeError) as e:
            record["backup_stage"]={"state":"BACKUP_HOLD",
                "reason":str(e) if isinstance(e,Hold) else type(e).__name__}
    else:record["backup_stage"]={"state":"V31_NOT_FINAL_BACKUP_NOT_ATTEMPTED"}
    journal(root,record,"P11","BACKUP_ONE_SHOT_RECONCILED")
    after=census(root,m,repo,private=True)
    record.update({k:v for k,v in after.items()
                   if k in ("v31","ownerport","poller_v4","roles30","backup","disk",
                            "stops","stages","coverage","blockers")})
    record["completed_at"]=utc()
    record["status"]="INCOMPLETE_NATIVE_ACCEPTANCE_REQUIRED"
    record["private_evidence_delivery"]=private_receipt(root,record)
    journal(root,record,"FINAL","NO_FAKE_FULL_ACTIVE")
    return record

def launch(root):
    safe_owner(root)
    repo=source(root);manifest(repo)
    previous=root/"control_reports"/REPORT_NAME
    intent=root/"state"/INTENT_NAME
    if previous.is_symlink() or intent.is_symlink():raise Hold("V4_STATE_SYMLINK")
    if intent.exists():return {"status":"PRIOR_V4_INTENT_NO_REPLAY",
       "receipt_exists":previous.is_file(),"report":str(previous)}
    body={"schema":SCHEMA,"source_sha256":digest(secure_bytes(pathlib.Path(__file__),100_000)),
          "state":"POSSIBLE_NATIVE_EFFECT","recorded_at":utc(),"boot_id":getboot()}
    fd=os.open(str(intent),os.O_CREAT|os.O_EXCL|os.O_WRONLY|getattr(os,"O_NOFOLLOW",0),0o600)
    with os.fdopen(fd,"w") as f:
        json.dump(body,f);f.write("\n");f.flush();os.fsync(f.fileno())
    log=root/"control_reports"/LOG_NAME
    if log.is_symlink():raise Hold("LOG_SYMLINK")
    with log.open("a",encoding="utf-8") as out:
        p=subprocess.Popen([sys.executable,"-I","-B",str(pathlib.Path(__file__)),"--run"],
            stdin=subprocess.DEVNULL,stdout=out,stderr=subprocess.STDOUT,
            cwd=str(root),close_fds=True,start_new_session=True)
    return {"status":"NATIVE_ONE_SHOT_DISPATCHED_NOT_FULL_ACCEPTANCE",
            "pid":p.pid,"report":str(previous)}

def selftest():
    assert len(PINS)==6 and len(STOP)==6 and len(CAPS)==11
    assert PINS[MAP_REL]=="3fc76dd06d6f245c9d25b580953ad648414ff977"
    assert MAX_WAIT>14000 and BACKUP_WAIT>600
    assert "nox_onemind_v4_intent.json"==INTENT_NAME
    return {"schema":SCHEMA,"selftest":"SOURCE_ONLY_PASS","checks":5,
       "K1":"NOT_PROBED"}

def main(argv=None):
    parser=argparse.ArgumentParser()
    modes=parser.add_mutually_exclusive_group(required=True)
    for mode in ("selftest","audit","launch","run","reconcile"):
        modes.add_argument("--"+mode,action="store_true")
    parser.add_argument("--root",default=str(ROOT))
    a=parser.parse_args(argv)
    if a.selftest:
        print(json.dumps(selftest(),sort_keys=True));return 0
    root=pathlib.Path(a.root)
    try:
        if a.run:
            lock=root/"state/nox_oneprint_v4.lock"
            if lock.is_symlink():raise Hold("LOCK_SYMLINK")
            with lock.open("a+") as f:
                try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
                except BlockingIOError:raise Hold("ONE_SHOT_ALREADY_RUNNING")
                result=run_once(root)
        elif a.launch:
            result=launch(root)
        else:
            repo=source(root)
            m=manifest(repo)
            result=census(root,m,repo,private=(a.reconcile and root==ROOT))
            result["status"]="READ_ONLY_K1_CENSUS_NOT_FULL_ACCEPTANCE"
            # Capture the original source-only status before any private readback.
            if root==ROOT:
                atomic(root/"control_reports/NOX_ONEMIND_COVERAGE_AUDIT_V4.json",result)
        print(json.dumps({"schema":SCHEMA,"status":result.get("status"),
            "boot_id":result.get("host_boot_id"),"source_validated":True,
            "full_active":False,
            "COMBANK_ACCEPTED":False,"S03_REPLAY_VERIFIED":False,
            "blocking_phase_count":len(result.get("blockers",[])),
            "report":str(root/"control_reports"/REPORT_NAME)},
            ensure_ascii=False,sort_keys=True))
        return 0 if (a.audit or a.reconcile or
             a.launch and result.get("status")=="NATIVE_ONE_SHOT_DISPATCHED_NOT_FULL_ACCEPTANCE") else 75
    except (Hold,OSError,ValueError,TypeError,KeyError) as e:
        print(json.dumps({"schema":SCHEMA,"status":"HOLD_OR_UNKNOWN_NATIVE_EFFECT",
          "reason":str(e)[:160] if isinstance(e,Hold) else type(e).__name__,
          "full_active":False},sort_keys=True))
        return 75
if __name__=="__main__":raise SystemExit(main())
