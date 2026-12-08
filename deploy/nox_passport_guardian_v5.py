#!/usr/bin/env python3
"""NOX HELION K1 passport v12.11: single supervised *observer* + bounded reconciliation.

One existing native poller, OwnerPort, queue, GPU broker, COMBANK and S03.
No new TaskID, no copied COLD weight, no deletion of unknown user data.
FLEET_15_PHYSICAL does not require completion of 56 downloads or 555 research.
"""
from __future__ import annotations
import argparse, datetime as dt, fcntl, hashlib, json, os, pathlib, re
import shutil, signal, stat, subprocess, sys, tempfile, time

ROOT=pathlib.Path("/workspace/nox")
SCHEMA="NOX.K1.Passport.Guardian.v5"
PASSPORT="deploy/nox_passport_autonomous_v12_11.json"
PASSPORT_BLOB="9072c8d721bf5872e76b45cccb4f6fc3d975af7d"
CHECKOUT="control_repo"
SCRIPT="deploy/nox_passport_guardian_v5.py"
REPORT="NOX_PASSPORT_V5_NATIVE.json"
STOP=("STOP","STOP_ALL","stop.active","stop_global","NOX_STOP","owner_stop.active")
W_EXT=(".gguf",".safetensors",".pt",".pth",".onnx",".bin",".ckpt")
PRIVATE_PIN="6e7522ea306aa64b1eacf71adec3e8ae4d179c2c"
PRIVATE_ROOT="state/nox_fullboot_exec_20261208"
PRIVATE_REL="nox-control/k1_megapatch_20261207"
SERVICE="nox_passport_guardian_v5"
PINS={
 "deploy/nox_k1_native_boot_v12.py":"57585ac6723bbf652f68a6769ebac64b697660ac",
 "deploy/nox_v136_auto15_native_24x7.py":"18511bb6d3b0f5837a9412da2782e043b9ea5a17",
 "deploy/nox_auto15_native_megafleet_v12_8.py":"313f798177fdb3c98781ccf0f1487635f52f4282",
 "deploy/nox_v138_cold_weight_lifecycle.py":"fefc43e3b32f033a20a05939f1b9bea3fc3df223",
 "deploy/load_all_models.py":"40fdea5678f154dea4cd13379e6f2308ecb1b566",
 "deploy/nox_v137_global_readback.py":"b04d38d75ffd15a4e5ed09004abcc32b81210051",
 "deploy/nox_v138_unique_backup_pc_disk.py":"753d435d041aa511e5d8ed469e0e994a5569b519",
 "deploy/model_map.json":"f45b6bed31d3008762f4539ae68acc06b62f465f",
 "deploy/nox_v138_weight_tiers.json":"701791a8856182b38c27cdaae9d89110bbd4dc0e"
}
class Hold(Exception):pass

def utc():return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
def digest(b):return hashlib.sha256(b).hexdigest()
def regular(path,limit=500000):
    if path.is_symlink() or not path.is_file():raise Hold("UNVERIFIED_FILE:"+path.name)
    fd=os.open(str(path),os.O_RDONLY|getattr(os,"O_NOFOLLOW",0))
    with os.fdopen(fd,"rb") as f:
        m=os.fstat(f.fileno())
        if not stat.S_ISREG(m.st_mode) or m.st_size>limit:raise Hold("FILE_TYPE_OR_SIZE:"+path.name)
        return f.read(limit+1)
def jsonfile(path,limit=500000):
    value=json.loads(regular(path,limit))
    if type(value)!=dict:raise Hold("OBJECT_REQUIRED:"+path.name)
    return value
def atomic(path,value):
    if path.is_symlink() or path.parent.is_symlink() or not path.parent.is_dir():
        raise Hold("UNTRUSTED_OUTPUT:"+path.name)
    fd,tmp=tempfile.mkstemp(prefix=".nox-passport-",dir=str(path.parent))
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(value,f,ensure_ascii=False,sort_keys=True,allow_nan=False)
            f.write("\n");f.flush();os.fsync(f.fileno())
        os.chmod(tmp,0o600);os.replace(tmp,path)
        df=os.open(str(path.parent),os.O_RDONLY|getattr(os,"O_DIRECTORY",0))
        try:os.fsync(df)
        finally:os.close(df)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def run(argv,timeout=35,cwd=None,env=None):
    """Kill whole child process group after timeout; don't leak private logs."""
    p=None
    try:
        with tempfile.TemporaryFile() as output:
            p=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=output,
                stderr=subprocess.STDOUT,start_new_session=True,close_fds=True,
                cwd=cwd,env=env)
            try:p.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                try:os.killpg(p.pid,signal.SIGTERM)
                except ProcessLookupError:pass
                try:p.wait(timeout=6)
                except subprocess.TimeoutExpired:
                    try:os.killpg(p.pid,signal.SIGKILL)
                    except ProcessLookupError:pass
                    try:p.wait(timeout=5)
                    except subprocess.TimeoutExpired:pass
                return None
            output.seek(0)
            return p.returncode,output.read(65536).decode("utf-8","replace")
    except OSError:
        if p is not None and p.poll() is None:
            try:os.killpg(p.pid,signal.SIGTERM)
            except ProcessLookupError:pass
        return None
def git(repo,args):
    v=run(["git","-C",str(repo)]+list(args),timeout=14)
    return v[1].strip() if v and v[0]==0 else None
def stops(root):
    return [s for s in STOP if any(os.path.lexists(str(p/s))
                 for p in (root,root/"state"))]
def host(root):
    if root!=ROOT:raise Hold("ONLY_NATIVE_K1_EFFECTS")
    if os.geteuid()!=0:raise Hold("NATIVE_ROOT_REQUIRED")
    for p in (root,root/"state",root/"control_reports",root/CHECKOUT,root/CHECKOUT/".git"):
        if p.is_symlink() or not p.is_dir():raise Hold("NATIVE_DIRECTORY_INVALID:"+p.name)
    if git(root/CHECKOUT,["symbolic-ref","--quiet","--short","HEAD"])!="ops-activate":
        raise Hold("CONTROL_BRANCH_DRIFT")
def passport(root):
    repo=root/CHECKOUT
    if git(repo,["rev-parse","HEAD:"+PASSPORT])!=PASSPORT_BLOB:
        raise Hold("PASSPORT_BLOB_PIN_CHANGED")
    if git(repo,["hash-object","--no-filters",str(repo/PASSPORT)])!=PASSPORT_BLOB:
        raise Hold("PASSPORT_WORKTREE_CHANGED")
    s=git(repo,["rev-parse","HEAD:"+SCRIPT])
    if not s or git(repo,["hash-object","--no-filters",str(pathlib.Path(__file__))])!=s:
        raise Hold("GUARDIAN_SOURCE_DRIFT")
    doc=jsonfile(repo/PASSPORT,100000)
    if doc.get("schema")!="NOX.Passport.Autonomous.K1.v12.11" or len(doc.get("models",[]))!=91:
        raise Hold("PASSPORT_SCHEMA_AND_MODELS")
    if len(doc.get("stages",[]))!=10 or len(doc.get("services",[]))!=18:
        raise Hold("PASSPORT_STAGES_AND_SERVICES")
    tiers=jsonfile(repo/"deploy/nox_v138_weight_tiers.json",60000).get("tiers",{})
    if {k:len(v) for k,v in tiers.items()}!={"hot":39,"warm":17,"cold":35}:
        raise Hold("MODEL_TIER_POLICY_COUNT_DRIFT")
    seen=set()
    for i,rec in enumerate(doc["models"],1):
        n=rec["name"];t=rec["tier"];rp=rec["relative_path"]
        if rec["ModelID"]!="MOD-%03d"%i or n in seen or n not in tiers[t]:
            raise Hold("MODEL_ID_OR_TIER_DRIFT")
        if not rp.startswith("models/") or pathlib.PurePosixPath(rp).is_absolute() or ".." in pathlib.PurePosixPath(rp).parts:
            raise Hold("MODEL_PATH_ESCAPE")
        seen.add(n)
    if seen!=set(sum((list(v) for v in tiers.values()),[])):
        raise Hold("MODEL_CATALOG_SET_DRIFT")
    for rel,sha in PINS.items():
        p=repo/rel
        if git(repo,["rev-parse","HEAD:"+rel])!=sha:
            raise Hold("DEPENDENCY_PIN_"+rel)
        if git(repo,["hash-object","--no-filters",str(p)])!=sha:
            raise Hold("DEPENDENCY_WORKTREE_"+rel)
    if doc.get("source_counts",{}).get("original_task_ids")!=4524:
        raise Hold("TASK_IDS_DRIFT")
    if doc.get("physical_boot",{}).get("target_pids")!=15:
        raise Hold("TARGET_FLEET_DRIFT")
    return doc
def resources(root):
    free=shutil.disk_usage(root).free/(2**30)
    ram=None
    try:
        cur=int(pathlib.Path("/sys/fs/cgroup/memory.current").read_text())
        maximum=pathlib.Path("/sys/fs/cgroup/memory.max").read_text().strip()
        if maximum!="max":ram=max(0,(int(maximum)-cur)/(2**30))
    except (OSError,ValueError):pass
    if ram is None:
        try:
            line=next(x for x in pathlib.Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable:"))
            ram=int(line.split()[1])/(1024**2)
        except (OSError,ValueError,StopIteration,IndexError):pass
    return {"disk_free_gib":round(free,2),"ram_headroom_gib":round(ram,2) if ram is not None else None}
def supervisor():
    p=run(["supervisorctl","status"],timeout=17)
    if not p or p[0]!=0:return {}
    return {match.group(1):match.group(2) for l in p[1].splitlines()
            if (match:=re.match(r"^(\S+)\s+(RUNNING|STOPPED|EXITED|FATAL|BACKOFF|STARTING)\b",l))}
def stage_path(root):return root/"state/nox_passport_v5"
def store(root,record):
    record["updated_at"]=utc()
    atomic(root/"control_reports"/REPORT,record)
def status_native(root):
    r=root/"control_reports/NOX_V136_AUTO15_NATIVE_24X7.json"
    try:
        x=jsonfile(r,300000)
        if x.get("schema")!="nox.native.auto15-24x7.v13.6":
            return {"status":"AUTO15_BAD_SCHEMA","physical_15":False}
        age=time.time()-r.stat().st_mtime
        if age>220 or age< -5:
            return {"status":"STALE_AUTO15_NATIVE_SAMPLE","physical_15":False,"age_s":round(age,1)}
        sample=x.get("sample2",{})
        physical=(sample.get("physical_15_verified") is True
             and x.get("exact_supervisor_configs",{}).get("exact") is True)
        return {"status":x.get("status","UNKNOWN"),"physical_15":physical,
                "worker_pid_count":sample.get("physical_worker_pids_verified"),
                "owner_healthy":x.get("native_owner",{}).get("native_owner_healthy") is True,
                "accepted_tasks":False,"receipt_sha256":digest(regular(r,300000))}
    except (Hold,OSError,ValueError,TypeError):
        return {"status":"NO_NATIVE_AUTO15_RECEIPT","physical_15":False}
def origin_private(root):
    stage=root/"state/nox_fullboot_exec_20261208"
    if stage.is_symlink() or not (stage/".git").is_dir():
        return None
    if git(stage,["rev-parse","HEAD"])!=PRIVATE_PIN:return None
    if git(stage,["remote","get-url","origin"]) not in (
        "https://gitlab.com/s-grouptwet/nox-helion-pp-private-build",
        "https://gitlab.com/s-grouptwet/nox-helion-pp-private-build.git"):
        return None
    return stage
def stage_private(root,record):
    """Fetch only one immutable approved GitLab SHA; never reset local state."""
    old=origin_private(root)
    if old:return old
    stage=root/"state/nox_fullboot_exec_20261208"
    if stage.exists() or stage.is_symlink():
        record["private_stage"]="EXISTING_STAGE_UNKNOWN_NOT_REPLACED";return None
    source="https://gitlab.com/s-grouptwet/nox-helion-pp-private-build.git"
    p=run(["git","clone","-q","--no-checkout","--filter=blob:none",source,str(stage)],
          100,cwd=str(root))
    if p is None or p[0]!=0:
        record["private_stage"]="FETCH_BLOCKED_PRIVATE_AUTH";return None
    p=run(["git","-C",str(stage),"fetch","--depth","1","origin",PRIVATE_PIN],100)
    if p is None or p[0]!=0:
        record["private_stage"]="FETCH_BLOCKED_PINNED_COMMIT";return None
    p=run(["git","-C",str(stage),"checkout","--detach",PRIVATE_PIN],70)
    if p is None or p[0]!=0:
        record["private_stage"]="CHECKOUT_BLOCKED";return None
    trusted=origin_private(root)
    record["private_stage"]="PINNED_STAGE_AVAILABLE" if trusted else "PINNED_STAGE_NOT_VERIFIED"
    return trusted
def private_exec(root,stage,rel,args,timeout):
    if not stage:return {"status":"PRIVATE_SOURCE_NOT_AVAILABLE"}
    path=stage/"nox-control/k1_megapatch_20261207"/rel
    if path.is_symlink() or not path.is_file():
        return {"status":"PRIVATE_COMPONENT_NOT_STAGED"}
    in_git="nox-control/k1_megapatch_20261207/"+rel
    commit=git(stage,["rev-parse","HEAD:"+in_git])
    filehash=git(stage,["hash-object","--no-filters",str(path)])
    if not commit or commit!=filehash:return {"status":"PRIVATE_SOURCE_DRIFT"}
    p=run([sys.executable,"-I","-B",str(path)]+list(args),timeout,cwd=str(root))
    if not p:return {"status":"TIMEOUT_UNKNOWN_EFFECT"}
    try:
        j=json.loads(p[1]);out={"status":j.get("status","UNKNOWN"),"schema":j.get("schema"),"rc":p[0]}
        for k in ("physical_worker_pid_count","owner_active_lease_count",
                  "owner_verified_accepted_outcomes_seen"):
            if k in j:out[k]=j[k]
        return out
    except (ValueError,TypeError):
        return {"status":"PRIVATE_OUTPUT_NOT_JSON","rc":p[0]}
def effect(root,record,key,argv,timeout=360,env=None,required_schema=None,receipt=None):
    """At-most-once until native readback reconciles a previous possible effect."""
    folder=stage_path(root)
    if folder.is_symlink():raise Hold("JOURNAL_SYMLINK")
    folder.mkdir(mode=0o700,exist_ok=True)
    file=folder/(key+".json")
    if file.exists() or file.is_symlink():
        old=jsonfile(file,50000)
        if old.get("state")=="POSSIBLE_EFFECT":
            return {"status":"PENDING_UNKNOWN_EFFECT_NO_REPLAY"}
        if old.get("state")=="RETURNED_RC0_NATIVE_POST_UNKNOWN":
            return {"status":"NATIVE_POST_RECONCILE_REQUIRED"}
        return {"status":"ALREADY_ATTEMPTED_USE_READBACK","previous_state":old.get("state")}
    if stops(root):return {"status":"STOP_ACTIVE_NO_EFFECT"}
    start=time.time()
    atomic(file,{"schema":SCHEMA,"state":"POSSIBLE_EFFECT","at":utc(),
                 "source":key,"argv_digest":digest(json.dumps(argv).encode())})
    record["inflight"]=key
    store(root,record)
    p=run(argv,timeout,cwd=str(root),env=env)
    result={"status":"RETURNED_RC0_NATIVE_POST_UNKNOWN" if p and p[0]==0 else "UNKNOWN_OR_HOLD",
            "rc":p[0] if p else None}
    if receipt and required_schema:
        try:
            rp=root/"control_reports"/receipt
            v=jsonfile(rp,300000)
            fresh=rp.stat().st_mtime>=start-3
            if fresh and v.get("schema")==required_schema:
                result["native_status"]=v.get("status","UNKNOWN")
                result["native_receipt_sha256"]=digest(regular(rp,300000))
                if p and p[0]==0:result["status"]="FRESH_NATIVE_RETURNED_NOT_TASK_ACCEPTED"
            else:result["native_status"]="STALE_OR_UNKNOWN_RECEIPT"
        except (Hold,OSError,ValueError,TypeError):
            result["native_status"]="NO_TRUSTED_RECEIPT"
    atomic(file,{"schema":SCHEMA,"at":utc(),"state":result["status"],"result":result})
    record["inflight"]=None
    return result
def scan_models(root,policy):
    result={"hot":{},"warm":{},"cold":{}}
    for model in policy["models"]:
        name=model["name"];tier=model["tier"]
        path=root/model["relative_path"]
        if path.is_symlink():state="UNTRUSTED_PATH"
        elif not path.exists():state="ABSENT"
        elif not path.is_dir():state="WRONG_KIND"
        else:
            count=0
            try:
                for base,dirs,files in os.walk(path,followlinks=False):
                    if any((pathlib.Path(base)/f).is_symlink() for f in files):
                        count=-1;break
                    count+=sum(f.lower().endswith(W_EXT) for f in files)
                    if count>3000:count=-1;break
                state="PRESENT_UNVERIFIED_SHA" if count>0 else "NO_WEIGHT_FILES" if count==0 else "UNTRUSTED_CONTENT"
            except OSError:state="SCAN_FAILED"
        result[tier][name]=state
    return result
def model_next(root,policy,states):
    order=policy["model_priorities"]["priority_boot_models"]+[x["name"] for x in policy["models"] if x["tier"]=="hot"]+[x["name"] for x in policy["models"] if x["tier"]=="warm"]
    byname={x["name"]:x for x in policy["models"]}
    seen=set();blocked=[];unknown=[]
    free=resources(root)["disk_free_gib"]
    for name in order:
        if name in seen:continue
        seen.add(name)
        m=byname[name];state=states[m["tier"]][name]
        if state not in ("ABSENT","NO_WEIGHT_FILES"):continue
        attempt=stage_path(root)/("model_"+name+".json")
        if attempt.exists() or attempt.is_symlink():continue
        need=m.get("size_gb")
        if not isinstance(need,(int,float)) or need<=0:
            unknown.append(name)
            continue
        if free<12+float(need)+3:
            blocked.append({"name":name,"required_gib":round(15+float(need),2)})
            continue
        return {"status":"ELIGIBLE","name":name,"deferred_no_size":len(unknown),
                "deferred_disk":len(blocked)}
    return {"status":"NO_ELIGIBLE_MISSING_OR_ALL_ATTEMPTED",
            "missing_size_names":unknown,"insufficient_space":blocked[:20]}
def models_one(root,policy,record):
    prior=scan_models(root,policy)
    counts={k:{s:list(v.values()).count(s) for s in set(v.values())} for k,v in prior.items()}
    record["model_census"]=counts
    if record.get("fleet",{}).get("physical_15") is not True:
        record["model_action"]={"status":"FLEET_PHYSICAL_FIRST_NO_MODEL_DOWNLOAD"};return
    if any(v in ("PRESENT_UNVERIFIED_SHA","UNTRUSTED_CONTENT","UNTRUSTED_PATH")
           for v in prior["cold"].values()):
        # Native v13.8 owns SHA/open-FD/active-service checks; max one 50GiB wave
        # per calendar day per K1. Unknown previous result is not replayed.
        day=dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d")
        r=effect(root,record,"cold_v138_"+day,
           [sys.executable,"-I","-B",str(root/CHECKOUT/"deploy/nox_v138_cold_weight_lifecycle.py"),"--apply"],
           750,required_schema="nox.native.cold-lifecycle.v13.8",receipt="NOX_V138_COLD_WEIGHTS.json")
        record["cold_action"]=r
    else:record["cold_action"]={"status":"NO_COLD_WEIGHT_CANDIDATES_ON_MAPPED_PATHS"}
    if stops(root):return
    plan=model_next(root,policy,prior)
    if plan["status"]!="ELIGIBLE":
        record["model_action"]=plan;return
    model=plan["name"]
    env=os.environ.copy()
    env.update({"NOX_LOAD_SERVE":"0","NOX_LOAD_WARM":"0","NOX_LOAD_GPU_TIER":"1",
                "NOX_LOAD_HEAVY":"1","NOX_DL_WORKERS":"1","NOX_PLACEMENT":"disk",
                "NOX_LOAD_FORCE":"0"})
    r=effect(root,record,"model_"+model,
       [sys.executable,"-I","-B",str(root/CHECKOUT/"deploy/load_all_models.py"),"--only",model],
       1500,env=env,required_schema=None)
    record["model_action"]={"name":model,**r,"SHA_INDEPENDENT":"REQUIRES_PRIMARY_SOURCE_OR_PIN"}
    # A model downloaded is not yet a trustworthy active inference endpoint.
    try:
        m=jsonfile(root/"state/model_shas"/(model+".json"),300000)
        text=m.get("integrity","")
        if (m.get("name")==model and not m.get("sha_mismatch")
            and isinstance(text,str) and text.startswith(("PINNED:","CROSS-CHECKED:"))):
            record["model_action"]["SHA_INDEPENDENT"]="LOADER_INDEPENDENT_MATCH_MANIFEST"
    except (Hold,OSError,ValueError,TypeError):pass
def backup_once(root,record):
    if stops(root):return {"status":"STOP_ACTIVE"}
    cfg=root/"state/nox_pc_backup_v138.json"
    if not cfg.is_file() or cfg.is_symlink():
        return {"status":"OWNER_PC_BACKUP_TUNNEL_NOT_CONFIGURED"}
    mode=cfg.stat()
    if not stat.S_ISREG(mode.st_mode) or mode.st_uid!=0 or mode.st_mode&0o077:
        return {"status":"PC_BACKUP_CONFIG_PERMISSIONS"}
    rp=root/"control_reports/NOX_V138_UNIQUE_PC_DISK_BACKUP.json"
    try:
        old=jsonfile(rp,150000)
        if old.get("status")=="BACKUP_VERIFIED_2_OF_2_ENCRYPTED" and time.time()-rp.stat().st_mtime<86400:
            return {"status":"TWO_ENCRYPTED_SHA_BACKUPS_VERIFIED_RESTORE_NOT_TESTED"}
    except (Hold,OSError,ValueError,TypeError):pass
    return effect(root,record,"unique_backup_v138",
         [sys.executable,"-I","-B",str(root/CHECKOUT/"deploy/nox_v138_unique_backup_pc_disk.py"),"--apply"],
         800,required_schema="nox.unique.backup.pc-disk.v13.8",receipt="NOX_V138_UNIQUE_PC_DISK_BACKUP.json")
def publish_native(root,record):
    """Send only a fixed-size, sanitized receipt through the existing PRIVATE GitLab channel."""
    stage=origin_private(root)
    if stage is None:return "PRIVATE_NATIVE_RECEIPT_STAGE_NOT_AVAILABLE"
    rel="nox-control/k1_megapatch_20261207/nox_k1_private_receipt.py"
    publisher=stage/rel
    if publisher.is_symlink() or not publisher.is_file():return "PRIVATE_PUBLISHER_ABSENT"
    if git(stage,["rev-parse","HEAD:"+rel])!=git(stage,["hash-object","--no-filters",str(publisher)]):
        return "PRIVATE_PUBLISHER_SHA_UNVERIFIED"
    path=root/"control_reports/NOX_PASSPORT_V5_PRIVATE_SANITIZED.json"
    payload={"schema":"NOX.Core.OnePrint.v1","observed_at":utc(),
             "status":"NOX_PASSPORT_V5_NATIVE_CENSUS_NOT_FULL_ACCEPTANCE",
             "source_sha":digest(regular(pathlib.Path(__file__),100000)),
             "autostart":"NOT_ATTESTED",
             "all_64_packages_accepted":False,
             "aq_unresolved":len(record.get("unresolved",[])),
             "model_policy_status":"HOT39_WARM17_COLD35_ON_DEMAND",
             "native_started":True}
    atomic(path,payload)
    p=run([sys.executable,"-I","-B",str(publisher),
           "--checkout",str(stage),"--receipt",str(path)],110,cwd=str(root))
    return "PRIVATE_NATIVE_RECEIPT_PUBLISHED" if p and p[0]==0 else "PRIVATE_NATIVE_RECEIPT_NOT_VERIFIED"

def legacy_effect_inflight(root):
    """Only treat exact final native stage receipts as reconciled, never an old intent."""
    combos=(
      ("state/nox_onemind_full_reconcile_v31.intent.json",
       "control_reports/NOX_ONEMIND_FULL_RECONCILE_V31.json","FINAL"),
      ("state/nox_onemind_v4_intent.json",
       "control_reports/NOX_ONEMIND_NATIVE_COVERAGE_V4.json","FINAL"))
    reasons=[]
    for intent,receipt,phase in combos:
        ip=root/intent
        if not ip.exists() and not ip.is_symlink():continue
        if ip.is_symlink():reasons.append("OLD_INTENT_SYMLINK");continue
        try:
            r=jsonfile(root/receipt,400000)
            if r.get("phase")!=phase or not r.get("completed_at"):
                reasons.append("OLD_TRANSACTION_NOT_FINAL:"+ip.name)
        except (Hold,OSError,ValueError,TypeError):
            reasons.append("OLD_TRANSACTION_RECEIPT_UNKNOWN:"+ip.name)
    return reasons

def cycle(root):
    host(root);policy=passport(root)
    state=stage_path(root)
    if state.is_symlink():raise Hold("STATE_SYMLINK")
    state.mkdir(mode=0o700,exist_ok=True)
    lock=state/"guardian.lock"
    if lock.is_symlink():raise Hold("LOCK_SYMLINK")
    with lock.open("a+") as lk:
        try:fcntl.flock(lk,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise Hold("ALREADY_RUNNING_SINGLE_GUARDIAN")
        rec={"schema":SCHEMA,"at":utc(),"status":"CYCLE_START_NOT_FULL_PASS",
             "passport":"v12.11","stops":stops(root),"resources":resources(root),
             "ownerport_created":False,"queue_created":False,"combank_written":False,
             "s03_written":False,"COMBANK_ACCEPTED":False,"S03_REPLAY_VERIFIED":False}
        store(root,rec)
        # Recheck real worker identities every cycle (not a stale startup receipt).
        check=run([sys.executable,"-I","-B",
            str(root/CHECKOUT/"deploy/nox_v136_auto15_native_24x7.py"),"--audit"],145,cwd=str(root))
        rec["fleet_readback_rc"]=check[0] if check else None
        rec["fleet"]=status_native(root)
        # Native preflight only. STOP never cleared, no true/false blanket override.
        if rec["stops"]:
            rec["status"]="HOLD_OWNER_STOP_INTENT"
            store(root,rec);return rec
        if rec["resources"]["disk_free_gib"]<5 or (rec["resources"]["ram_headroom_gib"] or 0)<1.5:
            rec["status"]="HOLD_FLEET_RESOURCE_GATE"
            if rec["resources"]["disk_free_gib"]<5:
                rec["cold_action"]=effect(root,rec,"cold_emergency",
                    [sys.executable,"-I","-B",str(root/CHECKOUT/"deploy/nox_v138_cold_weight_lifecycle.py"),"--apply"],
                    750,required_schema="nox.native.cold-lifecycle.v13.8",receipt="NOX_V138_COLD_WEIGHTS.json")
            store(root,rec);return rec
        sup=supervisor()
        rec["supervisor"]={n:sup.get(n,"ABSENT") for n in
           ("nox_autonomic_a_v12","nox_autonomic_b_v12","nox_autonomic_c_v12",
            "nox_control_poll","nox_cascade","nox_judges","nox_coder30b","nox_selfwork_auto15")}
        # G0-G2 native bootstrap must never block the physical 15 worker attempt.
        if not all(sup.get(n)=="RUNNING" for n in
                   ("nox_autonomic_a_v12","nox_autonomic_b_v12","nox_autonomic_c_v12")):
            rec["foundation_action"]=effect(root,rec,"foundation_native_v12",
                [sys.executable,"-I","-B",str(root/CHECKOUT/"deploy/nox_k1_native_boot_v12.py"),"--once"],320,
                required_schema="nox.k1.native-boot.v12.4",receipt="nox_k1_native_boot_v12.json")
        if not rec["fleet"].get("physical_15"):
            rec["fleet_action"]=effect(root,rec,"fleet_native_v136",
                [sys.executable,"-I","-B",str(root/CHECKOUT/"deploy/nox_v136_auto15_native_24x7.py"),"--install"],360,
                required_schema="nox.native.auto15-24x7.v13.6",receipt="NOX_V136_AUTO15_NATIVE_24X7.json")
            verify=run([sys.executable,"-I","-B",
                str(root/CHECKOUT/"deploy/nox_v136_auto15_native_24x7.py"),"--audit"],145,cwd=str(root))
            rec["fleet_recheck_rc"]=verify[0] if verify else None
            rec["fleet"]=status_native(root)
        # Cascade and roles are optional for PID readiness, mandatory for real work.
        trusted=origin_private(root)
        if not trusted:trusted=stage_private(root,rec)
        rec["owner_readback"]=private_exec(root,trusted,"nox_auto15_exact_native_evidence_v1.py",
                                            ["--root",str(root),"--audit"],120)
        rec["roles30"]=private_exec(root,trusted,"supermind/one_all/roles30v2/nox_role30_router_v2.py",
                                    ["--audit"],60)
        rec["legacy_inflight"]=legacy_effect_inflight(root)
        if trusted and not rec["legacy_inflight"]:
            protected=trusted/"nox-control/k1_megapatch_20261207/nox_native_full_boot_guard_v1.py"
            rel="nox-control/k1_megapatch_20261207/nox_native_full_boot_guard_v1.py"
            if (not protected.is_symlink() and protected.is_file()
                and git(trusted,["rev-parse","HEAD:"+rel])==
                    git(trusted,["hash-object","--no-filters",str(protected)])):
                rec["cascade_action"]=effect(root,rec,"owner_approved_cascade",
                    [sys.executable,"-I","-B",str(protected),
                     "--root",str(root),"--boot-protected"],240,
                    required_schema="NOX.K1.GUARDED.FULL_BOOT.v1",
                    receipt="NOX_NATIVE_FULL_BOOT_V1.json")
            else:rec["cascade_action"]={"status":"PRIVATE_CASCADE_SOURCE_UNVERIFIED"}
        else:rec["cascade_action"]={"status":"PRIVATE_PIN_STAGE_MISSING_OR_LEGACY_INFLIGHT"}
        rec["fleet"]=status_native(root)
        rec["acceptance"]={
          "A_FLEET15_PHYSICAL":rec["fleet"]["physical_15"],
          "B_FIRST_TASK_ACCEPTED":False,
          "C_15_PRODUCTIVE":False,
          "D_FULL_AUTONOMY":False,
          "evidence_rule":"NATIVE_COMBANK_AND_S03_REQUIRED_NOT_PINNED_SOURCE_CI"}
        # After workers and protected services only, reclaim/download one model.
        if rec["legacy_inflight"]:
            rec["model_action"]={"status":"OLDER_K1_EFFECT_NOT_RECONCILED_NO_MODEL_MUTATION"}
            rec["backup_action"]={"status":"OLDER_K1_EFFECT_NOT_RECONCILED"}
        else:
            models_one(root,policy,rec)
            rec["backup_action"]=backup_once(root,rec) if rec["fleet"]["physical_15"] else {"status":"WAIT_FLEET"}
        rec["status"]="FLEET_15_PHYSICAL_NOT_TASK_ACCEPTANCE" if rec["fleet"]["physical_15"] else "HOLD_FLEET15_NOT_PHYSICAL"
        rec["unresolved"]=[x for x in ("NO_NATIVE_COMBANK_ORIGINAL_TASK_ACCEPTANCE",
           "NO_NATIVE_S03_RESTART_REPLAY","CASCADE_VIBE_E2E_UNVERIFIED",
           "NO_SAFELY_APPROVED_POLLER_V4_CUTOVER","555_MECHANISMS_RESEARCH_NOT_RUNTIME",
           "OWNER_PC_DECRYPT_RESTORE_NOT_ATTESTED")]
        store(root,rec)
        rec["private_evidence_delivery"]=publish_native(root,rec)
        store(root,rec)
        return rec
def install(root):
    host(root);passport(root)
    if stops(root):raise Hold("STOP_ACTIVE_NOT_INSTALLING")
    if not pathlib.Path("/etc/supervisor/conf.d").is_dir():
        raise Hold("SUPERVISOR_CONFIG_DIRECTORY_MISSING")
    cfg=pathlib.Path("/etc/supervisor/conf.d")/(SERVICE+".conf")
    if cfg.is_symlink():raise Hold("SUPERVISOR_CONFIG_SYMLINK")
    rootlog=root/"logs"
    if rootlog.is_symlink():raise Hold("LOG_DIR_SYMLINK")
    rootlog.mkdir(mode=0o700,exist_ok=True)
    body=("[program:"+SERVICE+"]\n"
      +"command="+sys.executable+" -I -B "+str(root/CHECKOUT/SCRIPT)+" --watch\n"
      +"directory="+str(root)+"\nuser=root\n"
      +"autostart=true\nautorestart=true\nstartsecs=4\nstartretries=8\n"
      +"stopsignal=TERM\nstopwaitsecs=90\n"
      +"stdout_logfile="+str(rootlog/(SERVICE+".log"))+"\n"
      +"redirect_stderr=true\n")
    if cfg.exists():
        if regular(cfg,50000).decode()!=body:raise Hold("EXISTING_WATCH_CONFIG_DIFFERENT")
        action="EXISTING_CONFIG_UNCHANGED"
    else:
        fd=os.open(str(cfg),os.O_CREAT|os.O_EXCL|os.O_WRONLY|getattr(os,"O_NOFOLLOW",0),0o600)
        with os.fdopen(fd,"w") as f:
            f.write(body);f.flush();os.fsync(f.fileno())
        action="INSTALLED"
    current=supervisor()
    if current.get(SERVICE)=="RUNNING":
        return {"schema":SCHEMA,"status":"GUARDIAN_EXISTING_RUNNING","config":action}
    if current.get(SERVICE) in ("FATAL","BACKOFF","STARTING"):
        raise Hold("SUPERVISOR_GUARDIAN_EXISTING_UNHEALTHY")
    for argv in (["supervisorctl","reread"],["supervisorctl","update",SERVICE]):
        p=run(argv,45,cwd=str(root))
        if p is None or p[0]!=0:raise Hold("SUPERVISOR_UPDATE_UNKNOWN_EFFECT")
    time.sleep(5)
    native=supervisor().get(SERVICE,"UNKNOWN")
    if native not in ("RUNNING","STARTING"):
        raise Hold("WATCH_SUPERVISOR_NOT_RUNNING_AFTER_INSTALL")
    return {"schema":SCHEMA,"status":"WATCH_REGISTERED_NATIVE_PROCESS_NOT_FLEET15",
            "config":action,"supervisor_state":native}
def main(argv=None):
    ap=argparse.ArgumentParser()
    modes=ap.add_mutually_exclusive_group(required=True)
    for name in ("selftest","audit","once","watch","install","status"):
        modes.add_argument("--"+name,action="store_true")
    ap.add_argument("--root",default=str(ROOT))
    a=ap.parse_args(argv)
    if a.selftest:
        assert len(PINS)==9 and len(STOP)==6 and SERVICE.endswith("_v5")
        assert PASSPORT_BLOB=="9072c8d721bf5872e76b45cccb4f6fc3d975af7d"
        print(json.dumps({"schema":SCHEMA,"selftest":"SOURCE_ONLY_PASS","checks":4,
                          "K1":"NOT_PROBED"}));return 0
    root=pathlib.Path(a.root)
    try:
        if a.status:
            p=root/"control_reports"/REPORT
            value=jsonfile(p,400000) if p.is_file() else {"status":"NO_NATIVE_GUARDIAN_REPORT"}
        elif a.audit:
            host(root);policy=passport(root)
            value={"schema":SCHEMA,"status":"READ_ONLY_POLICY_AND_HOST_PIN_VALID_NOT_15_PHYSICAL",
                   "models":len(policy["models"]),"stops":stops(root),"resources":resources(root),
                   "fleet":status_native(root)}
        elif a.install:value=install(root)
        elif a.watch:
            stop=[False]
            signal.signal(signal.SIGTERM,lambda *_:stop.__setitem__(0,True))
            signal.signal(signal.SIGINT,lambda *_:stop.__setitem__(0,True))
            while not stop[0]:
                try:cycle(root)
                except Exception as e:
                    # Persist failure, don't silently fake health on watchdog errors.
                    msg={"schema":SCHEMA,"status":"WATCH_CYCLE_HOLD",
                         "observed_at":utc(),"reason":type(e).__name__,
                         "COMBANK_ACCEPTED":False,"S03_REPLAY_VERIFIED":False}
                    try:atomic(root/"control_reports"/REPORT,msg)
                    except (OSError,ValueError,TypeError,Hold):pass
                    print(json.dumps(msg,sort_keys=True),flush=True)
                for _ in range(1800):
                    if stop[0]:break
                    time.sleep(1)
            return 0
        else:value=cycle(root)
        print(json.dumps({"schema":SCHEMA,"status":value.get("status","UNKNOWN"),
              "physical_15":value.get("fleet",{}).get("physical_15"),
              "COMBANK_ACCEPTED":False,"S03_REPLAY_VERIFIED":False},
             ensure_ascii=False,sort_keys=True))
        return 0 if a.audit or a.status or a.install or (a.once and value.get("fleet",{}).get("physical_15") is True) else 75
    except (Hold,OSError,ValueError,TypeError,KeyError) as e:
        print(json.dumps({"schema":SCHEMA,"status":"HOLD_NO_FAKE_NATIVE_PASS",
             "reason":str(e)[:160] if isinstance(e,Hold) else type(e).__name__},ensure_ascii=False))
        return 75
if __name__=="__main__":raise SystemExit(main())
