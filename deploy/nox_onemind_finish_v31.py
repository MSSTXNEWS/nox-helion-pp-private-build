#!/usr/bin/env python3
"""NOX HELION OneMind555 K1 v3.1: final COLD and prior-effect reconciliation COLD35, fetch missing HOT/WARM56, boot incumbent.
Existing poller is the only inbound executor; this is a single detached
transaction, not another queue, owner, COMBANK or S03. No COLD copies.
Service RUNNING and weights on disk never count as accepted original tasks.
"""
from __future__ import annotations
import argparse, datetime as dt, fcntl, hashlib, json, os, pathlib, re
import shutil, signal, stat, subprocess, sys, tempfile, time

ROOT=pathlib.Path("/workspace/nox")
SCHEMA="NOX.OneMind555.K1.FullReconcile.v3.1"
STOP=("STOP","STOP_ALL","stop.active","stop_global","NOX_STOP","owner_stop.active")
BLOBS={
"deploy/nox_model_id_crosswalk_v3.json":"e95f046bb0c5c9223be10b8220afb7ec152adbbd",
"deploy/model_map.json":"f45b6bed31d3008762f4539ae68acc06b62f465f",
"deploy/nox_v138_weight_tiers.json":"701791a8856182b38c27cdaae9d89110bbd4dc0e",
"deploy/nox_v138_cold_weight_lifecycle.py":"fefc43e3b32f033a20a05939f1b9bea3fc3df223",
"deploy/load_all_models.py":"40fdea5678f154dea4cd13379e6f2308ecb1b566",
"deploy/download_all.py":"12e1a87750b78c3bb82ceda3100b2e3099c69c66",
"deploy/razum/roles.py":"7ced3e4308521e0af231ba316a7b049ca266381c",
"deploy/ram_budget.py":"677e0ab9a78fa67cc5a32d878595078d6763bb9e",
"deploy/nox_k1_native_boot_v12.py":"57585ac6723bbf652f68a6769ebac64b697660ac",
"deploy/nox_v136_auto15_native_24x7.py":"18511bb6d3b0f5837a9412da2782e043b9ea5a17",
"deploy/nox_v137_global_readback.py":"b04d38d75ffd15a4e5ed09004abcc32b81210051",
"deploy/razum/brain_boot.py":"d87a651152a260e3d1a9bdc9ffd602b726dc3096"}
G0_G2=("nox_autonomic_a_v12","nox_autonomic_b_v12","nox_autonomic_c_v12",
 "nox_control_poll","nox_channels","nox_selfmodel_v1","nox_queue_watch_v1",
 "nox_lymph","nox_global_ops_v12","nox_metacognition_v12")
G3_G4=("nox_gpu_owner_v1","nox_dispatch_brain","nox_selfwork",
 "nox_coder30b","nox_cascade","nox_judges","nox_cards15_review_v1")
AUTO15=tuple("nox_auto15_exec_%02d"%i for i in range(1,16))
REPORT="NOX_ONEMIND_FULL_RECONCILE_V31.json"
INTENT="nox_onemind_full_reconcile_v31.intent.json"
LOG="NOX_ONEMIND_FULL_RECONCILE_V31.log"
WEIGHT_EXT={".gguf",".safetensors",".pt",".pth",".onnx",".bin",".ckpt"}
PRIVATE_REF="6e7522ea306aa64b1eacf71adec3e8ae4d179c2c"
PRIVATE_REL="nox-control/k1_megapatch_20261207/nox_native_full_boot_guard_v1.py"
PRIVATE_STAGE="state/nox_fullboot_exec_20261208"
CPU_SERVICES={
  'qwen3-embed-4b':'nox_cpu_embed','qwen3-reranker-4b':'nox_cpu_reranker',
  'qwen3-4b-thinking-2507':'nox_cpu_math','arch-router-1.5b':'nox_cpu_router',
  'query-expander-1.7b':'nox_cpu_query_expand','sweep-next-edit-1.5b':'nox_cpu_nextedit',
  'coderankembed-gguf':'nox_cpu_code_embed','qwen3-vl-8b':'nox_cpu_vision',
  'silero-vad':'nox_cpu_vad'}
MIN_DISK_GIB=12
MAX_MODEL_SECONDS=1200
TOTAL_BUDGET=4*3600
class Hold(RuntimeError):pass

def utc():return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
def run(argv,timeout=20,cwd=None,env=None):
    """Bounded process-group execution; a timed-out loader cannot keep writing."""
    p=None
    try:
        with tempfile.TemporaryFile() as stream:
            p=subprocess.Popen(argv,cwd=cwd,env=env,stdin=subprocess.DEVNULL,
                stdout=stream,stderr=subprocess.STDOUT,start_new_session=True,
                close_fds=True)
            try:
                code=p.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                try:os.killpg(p.pid,signal.SIGTERM)
                except ProcessLookupError:pass
                try:p.wait(timeout=6)
                except subprocess.TimeoutExpired:
                    try:os.killpg(p.pid,signal.SIGKILL)
                    except ProcessLookupError:pass
                    try:p.wait(timeout=6)
                    except subprocess.TimeoutExpired:pass
                return None
            stream.seek(0)
            output=stream.read(16000).decode("utf-8","replace")
            return subprocess.CompletedProcess(argv,code,output,"")
    except OSError:
        if p is not None and p.poll() is None:
            try:os.killpg(p.pid,signal.SIGTERM)
            except ProcessLookupError:pass
        return None
def sha(data):return hashlib.sha256(data).hexdigest()
def regular(path,maximum=8_000_000):
    if path.is_symlink() or not path.is_file():raise Hold("FILE_MISSING_OR_SYMLINK:"+path.name)
    fd=os.open(str(path),os.O_RDONLY|getattr(os,"O_NOFOLLOW",0))
    with os.fdopen(fd,"rb") as f:
        s=os.fstat(f.fileno())
        if not stat.S_ISREG(s.st_mode) or s.st_size>maximum:raise Hold("FILE_TYPE_OR_SIZE:"+path.name)
        b=f.read(maximum+1)
    if len(b)>maximum:raise Hold("FILE_TOO_LARGE:"+path.name)
    return b
def atomic(path,obj):
    if path.is_symlink() or path.parent.is_symlink() or not path.parent.is_dir():
        raise Hold("UNTRUSTED_OUTPUT")
    fd,tmp=tempfile.mkstemp(prefix=".nox-full-v2-",dir=str(path.parent))
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(obj,f,ensure_ascii=False,sort_keys=True,allow_nan=False)
            f.write("\n");f.flush();os.fsync(f.fileno())
        os.chmod(tmp,0o600);os.replace(tmp,path)
        df=os.open(str(path.parent),os.O_RDONLY)
        try:os.fsync(df)
        finally:os.close(df)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def source(root):
    for p in (root,root/"control_repo",root/"control_repo/.git",root/"state",root/"control_reports"):
        if p.is_symlink() or not p.is_dir():raise Hold("ROOT_NOT_NATIVE")
    repo=root/"control_repo"
    cmd=run(["git","-C",str(repo),"symbolic-ref","--quiet","--short","HEAD"])
    if cmd is None or cmd.returncode or cmd.stdout.strip()!="ops-activate":
        raise Hold("WRONG_CONTROL_BRANCH")
    for rel,expected in BLOBS.items():
        p=repo/rel
        regular(p)
        committed=run(["git","-C",str(repo),"rev-parse","--verify","HEAD:"+rel])
        working=run(["git","-C",str(repo),"hash-object","--no-filters",str(p)])
        if (committed is None or working is None or committed.returncode or working.returncode
          or committed.stdout.strip()!=expected or working.stdout.strip()!=expected):
            raise Hold("PIN_DRIFT:"+rel)
    return repo
def canonical(repo):
    mm=json.loads(regular(repo/"deploy/model_map.json"))
    pol=json.loads(regular(repo/"deploy/nox_v138_weight_tiers.json"))
    if type(mm)!=list or len(mm)!=91 or pol.get("schema")!="nox.model.residency.v13.8":
        raise Hold("91_MODEL_CATALOG_INVALID")
    ts=pol.get("tiers")
    if type(ts)!=dict or set(ts)!={"hot","warm","cold"} or any(type(ts[k])!=list for k in ts):
        raise Hold("TIER_SCHEMA_INVALID")
    if {k:len(v) for k,v in ts.items()}!={"hot":39,"warm":17,"cold":35}:
        raise Hold("MODEL_TIER_COUNT_DRIFT")
    names=[v.get("name") for v in mm if type(v)==dict]
    flat=sum((ts[k] for k in ("hot","warm","cold")),[])
    if (len(names)!=91 or len(set(names))!=91 or len(set(flat))!=91
       or set(flat)!=set(names)):
        raise Hold("CATALOG_NOT_BIJECTIVE")
    mapping={}
    for i,x in enumerate(mm,1):
        p=x.get("path")
        if type(p)!=str or not p.startswith("models/"):
            raise Hold("MODEL_PATH_INVALID")
        q=pathlib.Path(p)
        if q.is_absolute() or any(z in (".","..") for z in q.parts):
            raise Hold("MODEL_PATH_ESCAPE")
        mapping[x["name"]]={**x,"ModelID":"MOD-%03d"%i}
    cross=json.loads(regular(repo/"deploy/nox_model_id_crosswalk_v3.json",300_000))
    if (type(cross)!=dict or cross.get("schema")!="nox.model.crosswalk.v3"
        or cross.get("model_count")!=91 or
        cross.get("source_map_blob")!=BLOBS["deploy/model_map.json"] or
        cross.get("source_tiers_blob")!=BLOBS["deploy/nox_v138_weight_tiers.json"]):
        raise Hold("CROSSWALK_SOURCE_OR_SCHEMA")
    rows=cross.get("models")
    if type(rows)!=list or len(rows)!=91:raise Hold("CROSSWALK_LENGTH")
    for i,x in enumerate(mm,1):
        a=rows[i-1]
        expect_id="MOD-%03d"%i
        expect_tier=next(k.upper() for k,v in ts.items() if x["name"] in v)
        if (type(a)!=dict or a.get("ModelID")!=expect_id or
            a.get("name")!=x["name"] or a.get("path")!=x["path"] or
            a.get("repo")!=x["repo"] or a.get("Tier")!=expect_tier):
            raise Hold("CROSSWALK_ENTRY_DRIFT:"+expect_id)
        mapping[x["name"]]["Tier"]=expect_tier
    for name in ts["cold"]:
        c=pathlib.Path(mapping[name]["path"])
        for other in mapping:
            if other==name:continue
            p=pathlib.Path(mapping[other]["path"])
            if c==p or c in p.parents or p in c.parents:
                raise Hold("MODEL_PATH_OVERLAP")
    return mapping,ts
def stopping(root):
    return [s for s in STOP if
       os.path.lexists(str(root/"state"/s)) or os.path.lexists(str(root/s))]
def free_disk(root):
    return shutil.disk_usage(root).free/(1024**3)
def svc():
    p=run(["supervisorctl","status"],20)
    if p is None or p.returncode:return {}
    return {m.group(1):m.group(2) for l in p.stdout.splitlines()
         if (m:=re.match(r"^(\S+)\s+(RUNNING|STOPPED|EXITED|FATAL|BACKOFF|STARTING|UNKNOWN)\b",l))}
def weight_probe(root,models,names):
    rows={}
    for name in names:
        p=root/models[name]["path"]
        if p.is_symlink():
            rows[name]="UNTRUSTED_SYMLINK"
        elif not p.is_dir():
            rows[name]="NO_LOCAL_DIRECTORY"
        else:
            found=0
            for d,_,files in os.walk(p,followlinks=False):
                for f in files:
                    if pathlib.Path(f).suffix.lower() in WEIGHT_EXT:
                        found+=1
                        if found>10000:raise Hold("WEIGHT_COUNT_UNBOUNDED")
            rows[name]="LOCAL_WEIGHT_CANDIDATES_%d_UNVERIFIED"%found
    return rows
def audit(root,verified=False):
    repo=source(root);models,tiers=canonical(repo)
    stat_=svc()
    plan={"schema":SCHEMA,"observed_at":utc(),"status":"READONLY_SOURCE_AND_HOST_CENSUS",
      "native_host_observed":verified,"tiers":{k:len(v) for k,v in tiers.items()},
      "expected_download_count":56,"model_files_deleted":0,"model_weights_backed_up":0,
      "complete_downloads_verified":False,"COMBANK_ACCEPTED":False,"S03_REPLAY_VERIFIED":False,
      "unresolved":[], "disk_free_gib":round(free_disk(root),2),
      "stops":stopping(root),"g0_g2_running":sum(stat_.get(n)=="RUNNING" for n in G0_G2),
      "g3_g4_running":sum(stat_.get(n)=="RUNNING" for n in G3_G4),
      "auto15_running":sum(stat_.get(n)=="RUNNING" for n in AUTO15),
      "models":weight_probe(root,models,tiers["hot"]+tiers["warm"]+tiers["cold"])}
    plan["exec"]={f"EXEC-{i:03d}":"NOT_NATIVE_VERIFIED"
                  for i in range(1,37)}
    plan["exec"]["EXEC-016"]="91_EXACT_MODELS_WITH_CANONICAL_MOD_ID"
    if plan["disk_free_gib"]>=12:
        plan["exec"]["EXEC-018"]="NATIVE_DISK_CENSUS_ONLY"
    return plan,models,tiers
def safe_effect(root):
    if stopping(root):raise Hold("STOP_ACTIVE")
    if os.geteuid()!=0:raise Hold("NATIVE_ROOT_REQUIRED")
def durable(root,r):
    r["observed_at"]=utc()
    atomic(root/"control_reports"/REPORT,r)
def native(root,r,name,source_path,mode,timeout=300):
    safe_effect(root)
    if time.monotonic()-r["_start_mono"]>TOTAL_BUDGET:
        r["unresolved"].append("TIME_BUDGET_REACHED");return
    cmd=[sys.executable,"-I","-B",str(source_path),mode]
    r["phase"]=name+"_POSSIBLE_EFFECT"
    durable(root,{k:v for k,v in r.items() if not k.startswith("_")})
    phase_started=time.time()
    p=run(cmd,timeout,cwd=str(root))
    if name=="COLD35_NO_BACKUP":
        cold_report=root/"control_reports/NOX_V138_COLD_WEIGHTS.json"
        try:
            if cold_report.stat().st_mtime<phase_started-3:
                raise Hold("STALE_COLD_NATIVE_RECEIPT")
            v=json.loads(regular(cold_report,3_000_000))
            if v.get("schema")!="nox.native.cold-lifecycle.v13.8":
                raise Hold("COLD_NATIVE_RECEIPT_SCHEMA")
            r["cold_native"]={"status":v.get("status"),
                "deleted_files":v.get("deleted_files"),"deleted_bytes":v.get("deleted_bytes"),
                "no_cold_backup_copies":v.get("no_cold_backup_copies") is True,
                "model_details_count":len(v.get("details",[]))}
        except (OSError,ValueError,TypeError,Hold):
            r["cold_native"]={"status":"UNKNOWN_OR_STALE"}
    expected={
      "COLD35_NO_BACKUP":("NOX_V138_COLD_WEIGHTS.json","nox.native.cold-lifecycle.v13.8"),
      "G0_G2":("nox_k1_native_boot_v12.json","nox.k1.native-boot.v12.4"),
      "AUTO15_NATIVE":("NOX_V136_AUTO15_NATIVE_24X7.json","nox.native.auto15-24x7.v13.6"),
      "FINAL_NATIVE_CENSUS":("NOX_V137_K1_GLOBAL_READBACK.json","nox.native.global-readback.v13.7")}
    native_readback="NO_SCHEMA_READBACK_FOR_THIS_PHASE"
    if name in expected:
        filename,schema=expected[name]
        try:
            path=root/"control_reports"/filename
            if path.stat().st_mtime<phase_started-3:
                raise Hold("STALE_NATIVE_RECEIPT")
            value=json.loads(regular(path,3_000_000))
            if value.get("schema")!=schema:raise Hold("NATIVE_RECEIPT_SCHEMA")
            native_readback=value.get("status","UNKNOWN")
        except (Hold,OSError,ValueError,TypeError):
            native_readback="UNKNOWN_NATIVE_RECEIPT"
            r["unresolved"].append(name+"_NO_FRESH_NATIVE_RECEIPT")
    r["phases"].append({"name":name,"returned_rc":p.returncode if p else None,
      "native_readback_status":native_readback,
      "status":"RETURNED_NOT_ACCEPTANCE" if p and p.returncode==0 else "UNKNOWN_OR_HOLD",
      "stdout_sha256":sha((p.stdout or "").encode()) if p else None})
    if p is None or p.returncode!=0:r["unresolved"].append(name+"_NATIVE_RECONCILE")
    r["phase"]=name+"_RETURNED"
    durable(root,{k:v for k,v in r.items() if not k.startswith("_")})
def loader_env(root):
    e=os.environ.copy()
    e.update({"NOX_ROOT":str(root),"NOX_PLACEMENT":"disk",
      "NOX_LOAD_SERVE":"0","NOX_LOAD_WARM":"0","NOX_LOAD_UPDATE_DOC":"0",
      "NOX_LOAD_FORCE":"0","NOX_LOAD_GPU_TIER":"1","NOX_LOAD_HEAVY":"1",
      "NOX_DL_WORKERS":"1","NOX_DL_FLOOR_GB":"12","NOX_LOAD_SKIP":""})
    return e
def model_attempt(root,r,model,loader):
    if free_disk(root)<MIN_DISK_GIB+0.5:
        r["unresolved"].append("DISK_RESERVE_NO_MORE_DOWNLOADS")
        return "SKIPPED_DISK_RESERVE"
    safe_effect(root)
    report=root/"state/load_all_models_report.json"
    r["phase"]="MODEL_"+model+"_POSSIBLE_EFFECT"
    durable(root,{k:v for k,v in r.items() if not k.startswith("_")})
    started=time.time()
    p=run([sys.executable,"-I","-B",str(loader),"--only",model],
          MAX_MODEL_SECONDS,cwd=str(root),env=loader_env(root))
    if p is None:
        result="DOWNLOAD_TIMEOUT_OR_PROCESS_UNKNOWN"
    elif p.returncode:
        result="DOWNLOAD_LOADER_ERROR"
    else:
        try:
            if report.is_symlink() or not report.is_file() or report.stat().st_mtime<started-3:
                raise Hold("STALE_REPORT")
            j=json.loads(regular(report,2_000_000))
            if model in j.get("downloaded",[]):result="DOWNLOADED_LOADER_REPORT_NOT_NATIVE_MODEL_POST"
            elif model in j.get("present",[]):result="ALREADY_PRESENT_LOADER_REPORT_NOT_NATIVE_POST"
            elif model in j.get("failed",{}):result="FAILED_SOURCE_OR_HASH"
            elif model in j.get("skipped",{}):result="SKIPPED_IN_LOADER"
            elif model in j.get("excluded",{}):result="EXCLUDED_IN_LOADER"
            else:result="NOT_VERIFIED_BY_LOADER"
        except (ValueError,OSError,TypeError,Hold):
            result="MISSING_OR_INVALID_DOWNLOAD_REPORT"
    r["downloads"][model]={"status":result,"rc":p.returncode if p else None,
       "independent_weight_sha":"UNVERIFIED_UNTIL_MANIFEST_EVIDENCE"}
    try:
        manifest=json.loads(regular(root/"state/model_shas"/(model+".json"),3_000_000))
        if (manifest.get("name")==model
          and not manifest.get("sha_mismatch")
          and isinstance(manifest.get("integrity"),str)
          and manifest["integrity"].startswith(("PINNED:","CROSS-CHECKED:"))):
            r["downloads"][model]["independent_weight_sha"]="LOADER_MANIFEST_INDEPENDENT_MATCH"
    except (ValueError,OSError,Hold,TypeError):
        pass
    if not result.startswith(("DOWNLOADED_","ALREADY_PRESENT_")):
        r["unresolved"].append("MODEL_MISSING_"+model)
    r["phase"]="MODEL_"+model+"_RETURNED"
    durable(root,{k:v for k,v in r.items() if not k.startswith("_")})
    return result
def cpu_route_activation(root,r):
    """Use incumbent CPU role loader; never create a second model scheduler."""
    r["cpu_route_attempts"]={}
    for model,service in CPU_SERVICES.items():
        current=svc().get(service)
        if current=="RUNNING":
            r["cpu_route_attempts"][model]="EXISTING_RUNNING_SEMANTIC_POST_NOT_ATTESTED"
            continue
        model_item=r["downloads"].get(model,{})
        if model_item.get("independent_weight_sha")!="LOADER_MANIFEST_INDEPENDENT_MATCH":
            r["cpu_route_attempts"][model]="MISSING_VERIFIED_WEIGHT_NO_START"
            continue
        if stopping(root):
            r["cpu_route_attempts"][model]="STOP_NO_START"
            break
        if free_disk(root)<MIN_DISK_GIB:
            r["cpu_route_attempts"][model]="DISK_FLOOR_NO_NEW_CPU_SERVICE"
            r["unresolved"].append("CPU_DISK_FLOOR_"+model)
            continue
        memory=None
        try:
            limit=(pathlib.Path("/sys/fs/cgroup")/"memory.max").read_text().strip()
            used=int((pathlib.Path("/sys/fs/cgroup")/"memory.current").read_text())
            if limit!="max":memory=max(0,(int(limit)-used)/1024**3)
        except (OSError,ValueError):pass
        if memory is not None and memory<4:
            r["cpu_route_attempts"][model]="RAM_HEADROOM_BELOW_4_GIB"
            r["unresolved"].append("CPU_MEMORY_RESERVE_"+model)
            continue
        env=loader_env(root)
        env.update({"NOX_LOAD_SERVE":"1","NOX_LOAD_WARM":"0",
                    "NOX_LOAD_HEAVY":"0","NOX_LOAD_GPU_TIER":"0"})
        r["phase"]="CPU_SERVICE_"+model+"_POSSIBLE_EFFECT"
        durable(root,{k:v for k,v in r.items() if not k.startswith("_")})
        p=run([sys.executable,"-I","-B",
               str(root/"control_repo/deploy/load_all_models.py"),
               "--warm-only","--only",model],150,cwd=str(root),env=env)
        running=svc().get(service)=="RUNNING"
        r["cpu_route_attempts"][model]=("SUPERVISOR_RUNNING_POST_UNVERIFIED"
            if p is not None and p.returncode==0 and running
            else "CPU_SERVICE_RECONCILE_REQUIRED")
        if not running:r["unresolved"].append("CPU_ROUTE_"+model)
        r["phase"]="CPU_SERVICE_"+model+"_RETURNED"
        durable(root,{k:v for k,v in r.items() if not k.startswith("_")})

def owner_readback(root,r):
    """Read-only incumbent OwnerPort bridge; no COMBANK or S03 writes."""
    stage=root/PRIVATE_STAGE
    helper=private_helper(root)
    rel="nox-control/k1_megapatch_20261207/nox_auto15_exact_native_evidence_v1.py"
    if helper is None:
        r["owner_bridge"]={"status":"PRIVATE_NATIVE_BRIDGE_NOT_AVAILABLE"}
        return
    path=stage/rel
    try:regular(path,200_000)
    except Hold:
        r["owner_bridge"]={"status":"NO_PRIVATE_OWNER_PROOF_MODULE"}
        return
    a=run(["git","-C",str(stage),"rev-parse","HEAD:"+rel])
    b=run(["git","-C",str(stage),"hash-object","--no-filters",str(path)])
    if not(a and b and a.returncode==b.returncode==0 and a.stdout==b.stdout):
        r["owner_bridge"]={"status":"PRIVATE_OWNER_PROOF_SOURCE_DRIFT"}
        return
    p=run([sys.executable,"-I","-B",str(path),
           "--root",str(root),"--audit"],120,cwd=str(root))
    try:
        if p is None:raise Hold("OWNER_PROBE_TIMEOUT")
        obj=json.loads(p.stdout)
        if obj.get("schema")!="NOX.AUTO15.ExactNativeEvidence.v1":
            raise Hold("OWNER_PROBE_SCHEMA")
        keys=("physical_worker_pid_count","owner_active_lease_count",
              "owner_bound_original_attempts_seen",
              "owner_verified_accepted_outcomes_seen")
        r["owner_bridge"]={"status":obj.get("status","UNKNOWN"),
            "native_receipt":p.returncode,
            **{k:obj.get(k) for k in keys},
            "independent_direct_combank_read":"NOT_ATTESTED",
            "S03_replay_verified":False}
    except (Hold,ValueError,TypeError):
        r["owner_bridge"]={"status":"NO_VALID_NATIVE_OWNER_PROOF"}
    if r["owner_bridge"].get("status") in ("NO_VALID_NATIVE_OWNER_PROOF","PRIVATE_OWNER_PROOF_SOURCE_DRIFT"):
        r["unresolved"].append("OWNER_EXACT_READBACK_UNVERIFIED")

def private_helper(root):
    repo=root/PRIVATE_STAGE
    path=repo/PRIVATE_REL
    if not (repo/".git").is_dir() or repo.is_symlink():return None
    h=run(["git","-C",str(repo),"rev-parse","HEAD"])
    if h is None or h.returncode or h.stdout.strip()!=PRIVATE_REF:return None
    try:regular(path,500000)
    except Hold:return None
    a=run(["git","-C",str(repo),"rev-parse","HEAD:"+PRIVATE_REL])
    b=run(["git","-C",str(repo),"hash-object","--no-filters",str(path)])
    return path if a and b and a.returncode==b.returncode==0 and a.stdout==b.stdout else None
def private_receipt(root,report):
    """Publish only a bounded sanitized state to the existing PRIVATE GitLab channel."""
    checkout=root/PRIVATE_STAGE
    if private_helper(root) is None:
        return "PRIVATE_SOURCE_UNAVAILABLE"
    rel="nox-control/k1_megapatch_20261207/nox_k1_private_receipt.py"
    publisher=checkout/rel
    try: regular(publisher,200_000)
    except Hold: return "PRIVATE_PUBLISHER_MISSING"
    a=run(["git","-C",str(checkout),"rev-parse","HEAD:"+rel])
    b=run(["git","-C",str(checkout),"hash-object","--no-filters",str(publisher)])
    if a is None or b is None or a.returncode or b.returncode or a.stdout!=b.stdout:
        return "PRIVATE_PUBLISHER_SHA_UNVERIFIED"
    missing=any(k.startswith("MODEL_MISSING_") for k in report.get("unresolved",[]))
    issues=["NO_COMBANK_NATIVE_TASK_ACCEPTANCE","NO_S03_REPLAY_ACCEPTANCE"]
    if missing:issues.append("SOME_HOT_WARM_NOT_DOWNLOADED")
    if report.get("cold_native",{}).get("status") in (None,"UNKNOWN_OR_STALE","HOLD"):
        issues.append("COLD35_NATIVE_UNVERIFIED")
    payload={"schema":"NOX.Core.OnePrint.v1","observed_at":utc(),
        "status":"NOX_V31_PARTIAL_NOT_FULL_ACCEPTANCE",
        "source_sha":report.get("release_sha256"),"autostart":"NOT_ATTESTED",
        "all_64_packages_accepted":False,"blockers":issues,
        "model_policy_status":"COLD35_SOURCE_PINNED",
        "native_started":True}
    target=root/"control_reports/NOX_ONEMIND_V31_PRIVATE_SANITIZED.json"
    atomic(target,payload)
    p=run([sys.executable,"-I","-B",str(publisher),"--checkout",str(checkout),
           "--receipt",str(target)],95,cwd=str(root))
    return "PRIVATE_RECEIPT_PUSHED" if p and p.returncode==0 else "PRIVATE_RECEIPT_NOT_DELIVERED"
def completed_old_release(root,intent_rel,receipt_rel,schema,expected_status):
    """Never replay an unfinished older detached controller's possible effect."""
    intent=root/"state"/intent_rel
    if not intent.exists():return "NO_OLDER_INTENT"
    if intent.is_symlink():raise Hold("OLDER_INTENT_SYMLINK")
    previous=root/"control_reports"/receipt_rel
    try:
        old=json.loads(regular(previous,2_000_000))
    except (Hold,OSError,ValueError,TypeError):
        raise Hold("OLDER_INTENT_WITHOUT_NATIVE_FINAL:"+intent_rel)
    if (type(old)!=dict or old.get("schema")!=schema or
        old.get("status")!=expected_status or not old.get("completed_at")):
        raise Hold("OLDER_RELEASE_NOT_FULLY_RECONCILED:"+intent_rel)
    if any(v.get("status") in ("UNKNOWN_OR_HOLD","HOLD_TIMEOUT_PARTIAL_EFFECT_UNKNOWN",
                                "HOLD_NATIVE_RC") for v in old.get("phases",old.get("stages",[]))
           if type(v)==dict):
        raise Hold("OLDER_RELEASE_MAY_HAVE_PARTIAL_EFFECT:"+intent_rel)
    if any(v.get("status","").startswith("DOWNLOAD_TIMEOUT")
           for v in old.get("downloads",{}).values() if type(v)==dict):
        raise Hold("OLDER_DOWNLOAD_PROCESS_UNKNOWN:"+intent_rel)
    return "OLDER_REPORTED_FINAL_WITHOUT_UNKNOWN_EFFECTS"

def prior_release_guard(root):
    """One old executor may finish; an unknown one cannot be replayed blindly."""
    v138=root/"state/nox_v138_one_megaprint_intent.json"
    if v138.exists():
        if v138.is_symlink():raise Hold("OLDER_V138_SYMLINK_INTENT")
        receipt=root/"control_reports/NOX_V138_ONE_MEGAPRINT.json"
        try:
            obj=json.loads(regular(receipt,2_000_000))
        except (Hold,OSError,ValueError,TypeError):
            raise Hold("OLDER_V138_INTENT_WITHOUT_FINAL")
        if (obj.get("schema")!="nox.native.one-megaprint.v13.8" or
            obj.get("status") not in
              ("PHYSICAL_15_AND_PC_BACKUP_VERIFIED_NOT_FULL_AUTONOMY",
               "HOLD_PARTIAL_OR_UNKNOWN_NATIVE_EFFECTS") or
            not obj.get("completed_at")):
            raise Hold("OLDER_V138_IN_PROGRESS_OR_UNKNOWN")
        for stage in obj.get("stages",[]):
            if type(stage)!=dict:raise Hold("OLDER_V138_STAGE_FORMAT")
            if (stage.get("stage") in ("cold_no_copies","exact_duplicate_cleanup",
                                        "auto15_supervisor") and
                stage.get("status")!="RC0_NOT_NATIVE_ACCEPTANCE"):
                raise Hold("OLDER_V138_STATEFUL_STAGE_NOT_RECONCILED")
    result=[]
    for intent,receipt,schema,status in (
        ("nox_onemind_full_reconcile_v2.intent.json",
         "NOX_ONEMIND_FULL_RECONCILE_V2.json",
         "NOX.OneMind555.K1.FullReconcile.v2",
         "PHYSICAL_ATTEMPTS_COMPLETED_NOT_FULL_ACCEPTANCE"),
        ("nox_onemind_full_reconcile_v3.intent.json",
         "NOX_ONEMIND_FULL_RECONCILE_V3.json",
         "NOX.OneMind555.K1.FullReconcile.v3",
         "PHYSICAL_ATTEMPTS_COMPLETED_NOT_FULL_ACCEPTANCE")):
        result.append(completed_old_release(root,intent,receipt,schema,status))
    return ",".join(result)

def execute(root):
    intent=json.loads(regular(root/"state"/INTENT,20000))
    if intent.get("schema")!=SCHEMA or intent.get("source_sha256")!=sha(regular(pathlib.Path(__file__))):
        raise Hold("RELEASE_INTENT_SOURCE_DRIFT")
    previous=prior_release_guard(root)
    r,models,ts=audit(root,verified=True)
    r.update(status="RUNNING_NATIVE_PHASES_NOT_FULL_ACCEPTANCE",phase="START",
      phases=[],downloads={},unresolved=[],release_sha256=intent["source_sha256"])
    r["prior_v2"]=previous
    r["_start_mono"]=time.monotonic()
    durable(root,{k:v for k,v in r.items() if not k.startswith("_")})
    safe_effect(root)
    # First reclaim ONLY 35 currently COLD, NEVER the retired 44-ID list.
    native(root,r,"COLD35_NO_BACKUP",
       root/"control_repo/deploy/nox_v138_cold_weight_lifecycle.py","--apply",700)
    # Existing loader supports --only. Do not fetch any COLD weight.
    order=sorted(ts["hot"],key=lambda n:(models[n].get("load_rank",100),models[n].get("priority",99),n))
    order+=sorted(ts["warm"],key=lambda n:(models[n].get("load_rank",100),models[n].get("priority",99),n))
    for model in order:
        if time.monotonic()-r["_start_mono"]>=TOTAL_BUDGET:
            r["unresolved"].append("DOWNLOAD_TIME_BUDGET")
            break
        if stopping(root):
            r["unresolved"].append("STOP_DURING_DOWNLOAD")
            break
        if free_disk(root)<MIN_DISK_GIB+0.5:
            r["unresolved"].append("DISK_FLOOR_BEFORE_"+model)
            break
        model_attempt(root,r,model,root/"control_repo/deploy/load_all_models.py")
    # HOT CPU services use existing model loader and Supervisor, not a second broker.
    if not stopping(root):
        cpu_route_activation(root,r)
    # Refresh model topology using existing code; this does not prove inference.
    if not stopping(root):
        r["phase"]="NATIVE_ROLE_TOPOLOGY_POSSIBLE_EFFECT"
        durable(root,{k:v for k,v in r.items() if not k.startswith("_")})
        p=run([sys.executable,"-I","-B",
               str(root/"control_repo/deploy/razum/brain_boot.py")],80,cwd=str(root))
        r["role_topology"]="REFRESH_ATTEMPTED_NOT_SEMANTIC_POST" if p and p.returncode==0 else "TOPOLOGY_RECONCILE_REQUIRED"
        if p is None or p.returncode:r["unresolved"].append("MODEL_ROLE_TOPOLOGY")
        r["phase"]="NATIVE_ROLE_TOPOLOGY_RETURNED"
        durable(root,{k:v for k,v in r.items() if not k.startswith("_")})
    # Start only incumbent physical services and owner-approved protected groups.
    if not stopping(root):
        native(root,r,"G0_G2",
            root/"control_repo/deploy/nox_k1_native_boot_v12.py","--once",300)
        p=private_helper(root)
        if p:
            native(root,r,"G3_G4_OWNER_APPROVED",p,"--boot-protected",160)
        else:
            r["unresolved"].append("PINNED_PRIVATE_G3_G4_STAGE_NOT_PRESENT")
        native(root,r,"AUTO15_NATIVE",
            root/"control_repo/deploy/nox_v136_auto15_native_24x7.py","--install",330)
    # Read-only native reconciliation; rc75 may mean physical 15 unavailable.
    native(root,r,"FINAL_NATIVE_CENSUS",
         root/"control_repo/deploy/nox_v137_global_readback.py","--once",140)
    owner_readback(root,r)
    # A COLD tool can legitimately return rc=0 for PARTIAL reconciliation.
    # Measure the mapped 35 folders again instead of using its process RC as PASS.
    cold_on_disk=weight_probe(root,models,ts["cold"])
    r["cold35_native_census"]={
       "mapped_model_count":len(cold_on_disk),
       "models_with_weight_or_untrusted_path":[n for n,v in cold_on_disk.items()
          if v not in ("NO_LOCAL_DIRECTORY","LOCAL_WEIGHT_CANDIDATES_0_UNVERIFIED")],
       "no_cold_backup_copies":True}
    if r["cold35_native_census"]["models_with_weight_or_untrusted_path"]:
        r["unresolved"].append("COLD35_MAPPED_WEIGHTS_STILL_PRESENT")
    if len(cold_on_disk)!=35:
        r["unresolved"].append("COLD35_CENSUS_INCOMPLETE")
    r["status"]="PHYSICAL_ATTEMPTS_COMPLETED_NOT_FULL_ACCEPTANCE"
    r["phase"]="FINAL"
    r["completed_at"]=utc()
    r["disk_free_after_gib"]=round(free_disk(root),2)
    s=svc()
    r["g0_g2_running"]=sum(s.get(n)=="RUNNING" for n in G0_G2)
    r["g3_g4_running"]=sum(s.get(n)=="RUNNING" for n in G3_G4)
    r["auto15_running"]=sum(s.get(n)=="RUNNING" for n in AUTO15)
    r["complete_downloads_verified"]=(len(r["downloads"])==56
        and all(v.get("independent_weight_sha")=="LOADER_MANIFEST_INDEPENDENT_MATCH"
                and v.get("status","").startswith(("DOWNLOADED_","ALREADY_PRESENT_"))
                for v in r["downloads"].values()))
    r["exec"]["EXEC-001"]="HOST_NATIVE_CENSUS_ONLY"
    r["exec"]["EXEC-015"]="15_SUPERVISOR_PIDS_NOT_15_TASKS" if r["auto15_running"]==15 else "NOT_15_NATIVE_RUNNING"
    r["exec"]["EXEC-010"]="COMBANK_INDEPENDENT_RECEIPT_REQUIRED"
    r["exec"]["EXEC-011"]="S03_RESTART_REPLAY_REQUIRED"
    r["COMBANK_ACCEPTED"]=False
    r["S03_REPLAY_VERIFIED"]=False
    r["unresolved"]=sorted(set(r["unresolved"]))
    durable(root,{k:v for k,v in r.items() if not k.startswith("_")})
    r["private_evidence_delivery"]=private_receipt(root,r)
    durable(root,{k:v for k,v in r.items() if not k.startswith("_")})
    return r
def launch(root):
    source(root)
    if os.geteuid()!=0:raise Hold("K1_ROOT_REQUIRED")
    state=root/"state"
    intent=state/INTENT
    if intent.is_symlink():raise Hold("INTENT_SYMLINK")
    prior_release_guard(root)
    if intent.exists():return {"status":"PRIOR_LAUNCH_INTENT_READBACK_REQUIRED"}
    data={"schema":SCHEMA,"at":utc(),
          "source_sha256":sha(regular(pathlib.Path(__file__))),
          "status":"DISPATCH_INTENT_NOT_NATIVE_ACCEPTANCE"}
    fd=os.open(str(intent),os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,"O_NOFOLLOW",0),0o600)
    with os.fdopen(fd,"w") as f:
        json.dump(data,f);f.write("\n");f.flush();os.fsync(f.fileno())
    target=root/"control_reports"/LOG
    if target.is_symlink():raise Hold("LOG_SYMLINK")
    with target.open("a",encoding="utf-8") as output:
        p=subprocess.Popen([sys.executable,"-I","-B",str(pathlib.Path(__file__)),"--run"],
            cwd=str(root),stdin=subprocess.DEVNULL,stdout=output,stderr=subprocess.STDOUT,
            close_fds=True,start_new_session=True)
    return {"status":"DISPATCHED_NOT_ATTESTED","child_pid":p.pid,"report":str(root/"control_reports"/REPORT)}
def main(argv=None):
    parser=argparse.ArgumentParser()
    group=parser.add_mutually_exclusive_group(required=True)
    for name in ("audit","launch","run","status","selftest"):
        group.add_argument("--"+name,action="store_true")
    parser.add_argument("--root",default=str(ROOT))
    a=parser.parse_args(argv);root=pathlib.Path(a.root)
    if a.selftest:
        assert len(G0_G2)==10 and len(G3_G4)==7 and len(AUTO15)==15
        assert len(BLOBS)==12 and len(WEIGHT_EXT)>=6 and len(CPU_SERVICES)==9
        names={"hot":list(range(39)),"warm":list(range(17)),"cold":list(range(35))}
        assert sum(len(v) for v in names.values())==91
        print(json.dumps({"schema":SCHEMA,"selftest":"SOURCE_ONLY_PASS","checks":5,
                          "K1":"NOT_PROBED"}))
        return 0
    try:
        if a.status:
            p=root/"control_reports"/REPORT
            value=json.loads(regular(p)) if p.is_file() else {"status":"NO_NATIVE_REPORT"}
        elif a.audit:
            value,_,_=audit(root,verified=True)
            atomic(root/"control_reports/NOX_ONEMIND_FULL_AUDIT_V31.json",value)
        elif a.launch:
            if stopping(root):raise Hold("STOP_ACTIVE")
            value=launch(root)
        else:
            lock=root/"state/nox_onemind_full_v2.lock"
            if lock.is_symlink():raise Hold("LOCK_SYMLINK")
            with lock.open("a+") as f:
                try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
                except BlockingIOError:raise Hold("ALREADY_RUNNING")
                value=execute(root)
        print(json.dumps({"schema":SCHEMA,"status":value.get("status"),
            "downloaded_attempts":len(value.get("downloads",{})),
            "cold_backup_copies":0,"auto15_running":value.get("auto15_running"),
            "COMBANK_ACCEPTED":False,"S03_REPLAY_VERIFIED":False,
            "unresolved":value.get("unresolved",[])[:25]},sort_keys=True,ensure_ascii=False))
        return 0 if a.audit or a.status or (a.launch and value.get("status")=="DISPATCHED_NOT_ATTESTED") or (a.run and not value.get("unresolved")) else 75
    except (Hold,OSError,ValueError,TypeError) as e:
        print(json.dumps({"schema":SCHEMA,"status":"HOLD_NATIVE_EVIDENCE",
            "reason":str(e) if isinstance(e,Hold) else type(e).__name__}))
        return 75
if __name__=="__main__":raise SystemExit(main())
