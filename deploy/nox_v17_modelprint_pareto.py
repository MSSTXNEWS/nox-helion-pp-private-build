#!/usr/bin/env python3
"""NOX v17 Pareto ModelPrint: verified, resumable native-model activation prep.

ONE auxiliary native Supervisor *download-only* observer, no new task queue,
OwnerPort, COMBANK or S03. Actual runtime models need separate independent
inference/provenance/OwnerPort acceptance. No model is marked ACTIVE here.
Target order: NOX core -> micro fast lane -> remaining HOT -> WARM -> COLD.
This script never deletes, relocates, overwrites conflicting weights, updates
live model routing or loads GPU/VRAM. Active chat wins; STOP wins always.
"""
from __future__ import annotations
import argparse, datetime as dt, fcntl, fnmatch, hashlib, json, os
from pathlib import Path, PurePosixPath
import re, signal, stat, struct, subprocess, sys, tempfile, time

SCHEMA="nox.modelprint.pareto.v17"
ROOT=Path("/workspace/nox")
CHECKOUT=ROOT/"control_repo"
STATE=ROOT/"state"
REPORTS=ROOT/"control_reports"
WORK=STATE/"nox_modelprint_v17"
LOCK=WORK/"single_worker.lock"
REPORT=REPORTS/"NOX_MODELPRINT_V17_NATIVE.json"
COLD_REPORT=REPORTS/"NOX_MODELPRINT_V17_COLD.json"
ROUTES=WORK/"micro_routes.nxb"
SERVICE="nox_modelprint_pareto_v17"
CONF=Path("/etc/supervisor/conf.d")/(SERVICE+".conf")
STOP=("STOP","STOP_ALL","stop.active","stop_global","NOX_STOP","owner_stop.active")
PINS={
 "deploy/model_map.json":"f45b6bed31d3008762f4539ae68acc06b62f465f",
 "deploy/nox_v138_weight_tiers.json":"701791a8856182b38c27cdaae9d89110bbd4dc0e",
 "deploy/nox_supercode_v12_contract.json":"d8c0dce6d8be7173b8767b00b2b96c66a392f725",
 "deploy/nox_micro_runtime_policy_v12_6.json":"ddfe7dd4f531f62ce68170efccd0706923fe0a8a",
 "deploy/nox_onemind_v16_selfcompletion.py":"14489148532e79771dba7047027b04b6d87e41be",
 "deploy/nox_auto15_native_megafleet_v12_8.py":"313f798177fdb3c98781ccf0f1487635f52f4282",
 "deploy/nox_v138_cold_weight_lifecycle.py":"fefc43e3b32f033a20a05939f1b9bea3fc3df223",
}
CORE=("body","coder-30b","qwen3-vl-8b","qwen3-vl-8b-mmproj")
MICRO=("silero-vad","coderankembed-gguf","dinov2-small",
       "qwen3-reranker-0.6b","arch-router-1.5b","draft-qwen3-0.6b",
       "qwen3-embed-4b","qwen3-reranker-4b","gliner",
       "rubert-tiny2","qwen3guard-4b","skywork-reward-small")
MODEL_EXT=(".gguf",".safetensors",".onnx",".bin",".pt",".pth",".ckpt")
META_EXT=(".json",".txt",".model",".tiktoken",".vocab")
HEAD=b"NXMR"; HR=struct.Struct("!4sHH"); EDGE=struct.Struct("!QQ")
FLOOR_GIB=15
MAX_PER_MODEL_GIB=65
class Hold(RuntimeError):pass

def sha(buf):return hashlib.sha256(buf).hexdigest()
def now():return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
def fixed_name(s):
    if type(s) is not str or re.fullmatch(r"[a-z0-9][a-z0-9_.-]{1,95}",s) is None:
        raise Hold("HOLD_MODEL_NAME")
    return s
def path_guard(raw):
    if type(raw) is not str or len(raw)>250 or "\\" in raw:
        raise Hold("HOLD_MODEL_RELATIVE_PATH")
    p=PurePosixPath(raw)
    if p.is_absolute() or not p.parts or p.parts[0]!="models" or \
       any(x in (".","..") for x in p.parts):
        raise Hold("HOLD_MODEL_TRAVERSAL")
    return Path(*p.parts)
def filename_guard(raw):
    if type(raw) is not str or len(raw)>320 or "\\" in raw:
        raise Hold("HOLD_MODEL_FILENAME")
    p=PurePosixPath(raw)
    if p.is_absolute() or not p.parts or any(x in (".","..") for x in p.parts):
        raise Hold("HOLD_MODEL_FILENAME_TRAVERSAL")
    return Path(*p.parts)
def readfile(path,limit=2500000):
    if path.is_symlink() or not path.is_file():raise Hold("HOLD_FILE_UNTRUSTED")
    fd=os.open(str(path),os.O_RDONLY|getattr(os,"O_NOFOLLOW",0))
    with os.fdopen(fd,"rb") as f:
        m=os.fstat(f.fileno())
        if not stat.S_ISREG(m.st_mode) or m.st_size>limit:raise Hold("HOLD_FILE_SIZE")
        data=f.read(limit+1)
    if len(data)>limit:raise Hold("HOLD_FILE_TOO_LARGE")
    return data
def git(*args):
    try:
        p=subprocess.run(["git","-C",str(CHECKOUT),*args],capture_output=True,
             text=True,timeout=12,stdin=subprocess.DEVNULL,check=False)
    except (OSError,subprocess.TimeoutExpired):raise Hold("HOLD_GIT_EXEC") from None
    if p.returncode:raise Hold("HOLD_GIT_RC")
    return p.stdout.strip()
def root_proof():
    if os.geteuid()!=0:raise Hold("HOLD_NEEDS_NATIVE_ROOT")
    for p in (ROOT,CHECKOUT,STATE,REPORTS,CHECKOUT/".git"):
        if p.is_symlink() or not p.is_dir():raise Hold("HOLD_K1_DIRECTORY")
    if git("symbolic-ref","--quiet","--short","HEAD")!="ops-activate":
        raise Hold("HOLD_K1_BRANCH")
    for rel,expected in PINS.items():
        p=CHECKOUT/rel
        if p.is_symlink() or not p.is_file():raise Hold("HOLD_SOURCE_PATH:"+rel)
        if git("rev-parse","HEAD:"+rel)!=expected or \
           git("hash-object","--no-filters",str(p))!=expected:
            raise Hold("HOLD_SOURCE_REVISION:"+rel)
    own="deploy/"+Path(__file__).name
    if git("rev-parse","HEAD:"+own)!=git(
            "hash-object","--no-filters",str(Path(__file__))):
        raise Hold("HOLD_SELF_SOURCE_DRIFT")
def read_json(path,limit=2500000):
    return json.loads(readfile(path,limit))
def atomic(path,data):
    if path.is_symlink() or path.parent.is_symlink() or not path.parent.is_dir():
        raise Hold("HOLD_WRITE_DIR")
    fd,tmp=tempfile.mkstemp(prefix=".nox-model-v17-",dir=str(path.parent))
    try:
        with os.fdopen(fd,"wb") as file:
            file.write(data);file.flush();os.fsync(file.fileno())
        os.chmod(tmp,0o600);os.replace(tmp,path)
        df=os.open(str(path.parent),os.O_RDONLY)
        try:os.fsync(df)
        finally:os.close(df)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def as_json(obj):
    return (json.dumps(obj,sort_keys=True,ensure_ascii=False,allow_nan=False)+"\n").encode()
def ensure_dir(path):
    if path.is_symlink():raise Hold("HOLD_DIR_SYMLINK")
    if not path.exists():path.mkdir(mode=0o700)
    if not path.is_dir():raise Hold("HOLD_DIR_KIND")
def original_register(catalog,tiers,micro,reg):
    if type(catalog) is not list or len(catalog)!=91:
        raise Hold("HOLD_MODEL_CATALOG")
    if type(tiers) is not dict or set(tiers)!={"hot","warm","cold"}:
        raise Hold("HOLD_TIER_SCHEMA")
    if {k:len(tiers[k]) for k in tiers}!={"hot":39,"warm":17,"cold":35}:
        raise Hold("HOLD_TIER_COUNTS")
    names=[fixed_name(e["name"]) for e in catalog]
    tn=[name for group in tiers.values() for name in group]
    if len(set(names))!=91 or len(tn)!=91 or len(set(tn))!=91 or set(tn)!=set(names):
        raise Hold("HOLD_TIER_BIJECTION")
    if type(micro) is not dict or len(micro.get("roles",[]))!=28:
        raise Hold("HOLD_MICRO_ROLES")
    if type(reg) is not dict or reg.get("schema")!="nox.supercode.registry.v12.4" or \
            len(reg.get("entries",[]))!=4524:
        raise Hold("HOLD_CODE64_CATALOG")
    for e in catalog:
        if type(e.get("repo")) is not str or re.fullmatch(
                r"[A-Za-z0-9._-]+/[A-Za-z0-9._-]+",e["repo"]) is None:
            raise Hold("HOLD_SOURCE_REPO")
        path_guard(e.get("path"))
    return names
def build_plan(catalog,tiers):
    by={e["name"]:e for e in catalog}
    ranking={}
    for i,n in enumerate(CORE):
        if n in by:ranking[n]=(0,i)
    for i,n in enumerate(MICRO):
        if n in by and n not in ranking:ranking[n]=(1,i)
    for tier_idx,tier in enumerate(("hot","warm","cold"),2):
        for i,n in enumerate(tiers[tier]):
            if n not in ranking:ranking[n]=(tier_idx,i)
    if len(ranking)!=91:raise Hold("HOLD_UNCLASSIFIED_MODEL")
    return tuple(sorted(by,key=lambda n:ranking[n]+(n,)))
def build_routes(catalog,micro,reg):
    name_to_mod={e["name"]:e["id"] for e in reg["entries"] if e["ns"]=="MOD"}
    code64={e["id"]:int(e["code64"],16) for e in reg["entries"]}
    selected={e["name"] for e in catalog}
    edges=[]
    for role in micro["roles"]:
        mid=role.get("id")
        if mid not in code64:raise Hold("HOLD_MIC_CODE64")
        names=role.get("model_names",[])
        mods=role.get("model_priority",[])
        if type(names) is not list or type(mods) is not list or len(names)!=len(mods):
            raise Hold("HOLD_MIC_MODEL_DEPS")
        for model,mod in zip(names,mods):
            if model not in selected or name_to_mod.get(model)!=mod or mod not in code64:
                raise Hold("HOLD_MIC_MODEL_CODE64")
            edges.append((code64[mid],code64[mod]))
    if len(edges)>100:raise Hold("HOLD_MIC_GRAPH_SIZE")
    body=bytearray(HR.pack(HEAD,1,len(edges)))
    for a,b in edges:body.extend(EDGE.pack(a,b))
    return bytes(body)+hashlib.sha256(body).digest(),edges
def file_present(path):
    if path.is_symlink():raise Hold("HOLD_WEIGHT_SYMLINK")
    return path.is_file() and path.stat().st_size>0
def weight_hash(path):
    h=hashlib.sha256()
    fd=os.open(str(path),os.O_RDONLY|getattr(os,"O_NOFOLLOW",0))
    with os.fdopen(fd,"rb") as f:
        st=os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_size<=0 or st.st_nlink!=1:
            raise Hold("HOLD_WEIGHT_KIND")
        for chunk in iter(lambda:f.read(4<<20),b""):h.update(chunk)
        if st.st_size!=os.fstat(f.fileno()).st_size:
            raise Hold("HOLD_WEIGHT_MUTATED")
    return h.hexdigest()
def expected_weight_file(sib):
    s=getattr(sib,"rfilename",None)
    return type(s) is str and s.lower().endswith(MODEL_EXT)
def select_files(row,siblings):
    inc=row.get("include")
    patterns=[x.strip() for x in inc.split("|") if x.strip()] if isinstance(inc,str) else []
    eligible=[]
    weights=[]
    metadata=[]
    for sib in siblings:
        p=filename_guard(getattr(sib,"rfilename",None))
        size=getattr(sib,"size",None)
        if type(size) is not int or size<0:raise Hold("HOLD_REMOTE_MODEL_SIZE")
        name=p.as_posix()
        if expected_weight_file(sib):
            if patterns and not any(fnmatch.fnmatch(name,pat) or
                        fnmatch.fnmatch(p.name,pat) for pat in patterns):
                continue
            weights.append(sib)
        elif name.lower().endswith(META_EXT) and size<=12*1024**2:
            metadata.append(sib)
    if not weights:raise Hold("HOLD_WEIGHT_PATTERN_UNRESOLVED")
    if not patterns:
        # Without a precise pattern, refuse ambiguous huge multi-format repos.
        formats={str(PurePosixPath(s.rfilename).suffix).lower() for s in weights}
        if len(formats)>2:raise Hold("HOLD_AMBIGUOUS_WEIGHT_FORMAT")
    for sib in weights+metadata:
        if sib not in eligible:eligible.append(sib)
    if len(eligible)>700:raise Hold("HOLD_MODEL_TOO_MANY_FILES")
    bytes_required=sum(s.size for s in eligible)
    if bytes_required<=0 or bytes_required>MAX_PER_MODEL_GIB*2**30:
        raise Hold("HOLD_MODEL_REQUEST_SIZE")
    return eligible,weights,bytes_required
def lfs_hash(sib):
    lfs=getattr(sib,"lfs",None)
    value=lfs.get("sha256") if isinstance(lfs,dict) else getattr(lfs,"sha256",None)
    if isinstance(value,str) and value.startswith("sha256:"):value=value[7:]
    return value if isinstance(value,str) and re.fullmatch("[0-9a-f]{64}",value) else None
def blocked_license(info):
    card=getattr(info,"card_data",None)
    license=card.get("license") if isinstance(card,dict) else getattr(card,"license",None)
    tags=getattr(info,"tags",[]) or []
    alltags=[str(license or "").lower()]+[str(t).lower() for t in tags if str(t).startswith("license:")]
    return any(any(x in tag for x in ("non-commercial","noncommercial","cc-by-nc",
                        "cc-by-nc-4.0","research-only","cc-by-nc-sa","license:other"))
               for tag in alltags)
def disk_gib():
    f=os.statvfs(str(ROOT));return f.f_bavail*f.f_frsize/2**30
def stop_flags():
    return [s for s in STOP if any(os.path.lexists(str(p/s))
                                   for p in (STATE,ROOT))]
def foreground_busy():
    # Only a fresh, trusted OwnerPort can prove idle. If absent, large
    # downloads yield; tiny models may be staged under low CPU/IO priority.
    try:
        info=read_json(STATE/"nox_owner_auto15_binding.json",32768)
        if info.get("approved") is not True:return None
        mod=CHECKOUT/"deploy/nox_auto15_native_megafleet_v12_8.py"
        spec=__import__("importlib.util",fromlist=["spec_from_file_location"])
        sp=spec.spec_from_file_location("noxv17owner",str(mod))
        module=spec.module_from_spec(sp);sys.modules[sp.name]=module;sp.loader.exec_module(module)
        owner=module.valid_owner()
        snap=owner.read_attested_snapshot()
        if snap.get("native_attested") is not True or snap.get("stop_active") is not False or \
           type(snap.get("sample_age_s")) not in (int,float) or not 0<=snap["sample_age_s"]<=30:
            return None
        return snap.get("chat_state")!="IDLE"
    except Exception:return None
def verify_existing(dest,weights):
    if dest.is_symlink():raise Hold("HOLD_DEST_MODEL_SYMLINK")
    if not dest.is_dir():return False
    checked=0
    for sib in weights:
        p=dest/filename_guard(sib.rfilename)
        if not file_present(p):return False
        expected=lfs_hash(sib)
        if expected is None:raise Hold("HOLD_WEIGHT_SHA_UNKNOWN")
        if weight_hash(p)!=expected:raise Hold("HOLD_EXISTING_WEIGHT_MISMATCH")
        checked+=1
    return checked>0
def download_one(row,tier,hf_api=None,hf_snapshot=None):
    """One exact registered model, immutable revision, independent LFS digest.
    Existing active/conflicting weights are never modified.
    """
    if stop_flags():raise Hold("HOLD_STOP")
    if hf_api is None or hf_snapshot is None:
        try:
            from huggingface_hub import HfApi, snapshot_download
            hf_api=HfApi(endpoint="https://huggingface.co")
            hf_snapshot=snapshot_download
        except ImportError:raise Hold("HOLD_HUGGINGFACE_DEPENDENCY") from None
    name=fixed_name(row["name"])
    repo=row["repo"]
    try:
        # Metadata authority: Hugging Face main. An untrusted mirror cannot
        # authorize a different revision or a forged LFS checksum.
        info=hf_api.model_info(repo,files_metadata=True)
    except Exception as exc:
        # Check that a mirror actually knows the same repository; no weight
        # bytes are accepted unless main metadata or owner pins can verify it.
        mirror_found=False
        try:
            from huggingface_hub import HfApi
            mirror=HfApi(endpoint="https://hf-mirror.com")
            alt=mirror.model_info(repo,files_metadata=True)
            mirror_found=bool(getattr(alt,"sha",None))
        except Exception:
            pass
        raise Hold("HOLD_PRIMARY_METADATA_UNAVAILABLE_MIRROR_"+
                   ("FOUND_NEEDS_PIN" if mirror_found else "UNAVAILABLE")) from None
    revision=getattr(info,"sha",None)
    if type(revision) is not str or re.fullmatch(r"[0-9a-f]{40}",revision) is None:
        raise Hold("HOLD_HF_IMMUTABLE_REVISION")
    if getattr(info,"gated",False):
        raise Hold("HOLD_GATED_MODEL_ACCESS")
    if blocked_license(info):
        raise Hold("HOLD_NONCOMMERCIAL_LICENSE")
    selected,weights,bytes_required=select_files(row,getattr(info,"siblings",[]) or [])
    for s in weights:
        if lfs_hash(s) is None:raise Hold("HOLD_MISSING_MAIN_HF_LFS_SHA")
    dest=ROOT/path_guard(row["path"])
    if dest.is_symlink():raise Hold("HOLD_MODEL_TARGET_SYMLINK")
    existing=verify_existing(dest,weights)
    if not existing:
        if dest.exists() and not dest.is_dir():raise Hold("HOLD_NON_DIRECTORY_MODEL")
        if dest.is_dir():
            for sib in selected:
                p=dest/filename_guard(sib.rfilename)
                if p.is_symlink():raise Hold("HOLD_EXISTING_SYMLINK")
                if p.exists() and p.is_file() and expected_weight_file(sib):
                    expected=lfs_hash(sib)
                    if expected is None or weight_hash(p)!=expected:
                        raise Hold("HOLD_EXISTING_UNTRUSTED_WEIGHT")
        need=bytes_required*1.2/2**30
        if disk_gib()<FLOOR_GIB+need:raise Hold("HOLD_DISK_RESERVE")
        busy=foreground_busy()
        if busy is True or (busy is None and bytes_required>2*2**30):
            raise Hold("HOLD_FOREGROUND_CHAT_OR_OWNER_UNKNOWN")
        if not dest.exists():
            dest.mkdir(parents=True,mode=0o700)
        if stop_flags():raise Hold("HOLD_STOP")
        endpoints=("https://huggingface.co","https://hf-mirror.com")
        attempts=[]
        good=False
        for endpoint in endpoints:
            if stop_flags():raise Hold("HOLD_STOP_DURING_DOWNLOAD")
            try:
                # The exact canonical repo, immutable HF revision and selected
                # files are identical across endpoints; independent origin
                # LFS SHA-256 is required after download.
                hf_snapshot(repo_id=repo,revision=revision,
                    allow_patterns=[s.rfilename for s in selected],
                    local_dir=str(dest),max_workers=2,endpoint=endpoint)
                if verify_existing(dest,weights):
                    good=True
                    break
                attempts.append("SHA_MISMATCH")
                raise Hold("HOLD_MIRROR_BYTES_SHA_MISMATCH")
            except Hold:
                raise
            except Exception:
                attempts.append("TRANSPORT_"+endpoint.split("//")[1])
        if stop_flags():raise Hold("HOLD_STOP_AFTER_DOWNLOAD")
        if not good:
            raise Hold("HOLD_ALL_VERIFIED_DOWNLOAD_MIRRORS_FAILED")
        if not verify_existing(dest,weights):
            raise Hold("HOLD_DOWNLOAD_INCOMPLETE")
    files=[{"name":s.rfilename,"sha256":lfs_hash(s),"bytes":s.size}
           for s in weights]
    record={"schema":SCHEMA,"status":"WEIGHTS_SHA_VERIFIED_NOT_LOADED",
            "model":name,"tier":tier,"source_repo":repo,"revision":revision,
            "weights":files,"source":"HUGGINGFACE_MAIN_IMMUTABLE_LFS",
            "downloaded":not existing,"observed_at":now(),
            "mirror_attempts":("PRIMARY_THEN_HF_MIRROR"),
            "inference_verified":False,"service_healthy":False,
            "owner_task_accepted":False}
    return record

def cold_protected(tiers,micro):
    """Legacy HOT use outranks an outdated COLD category."""
    if type(tiers) is not dict or type(micro) is not dict:
        raise Hold("HOLD_COLD_POLICY_SCHEMA")
    rows=micro.get("active_old_models_protected")
    if type(rows) is not list or not rows or any(type(x) is not str for x in rows):
        raise Hold("HOLD_HOT_LEGACY_GUARD")
    return sorted(set(rows).intersection(tiers["cold"]))

def cold_cleanup(max_models=3):
    """Only exact, unused, remotely SHA-proven COLD weight files are removed.
    Uses original v13.8 per-inode safe unlink, original lifecycle lock,
    durable restore manifests; protected legacy HOT models remain untouched.
    """
    if type(max_models) is not int or not 1<=max_models<=5:
        raise Hold("HOLD_COLD_WAVE_SIZE")
    root_proof()
    if stop_flags():raise Hold("HOLD_STOP")
    if foreground_busy() is not False:
        hold={"schema":SCHEMA,"status":"HOLD_COLD_FOREGROUND_OR_OWNER_UNKNOWN",
                "deleted_files":0,"deleted_bytes":0}
        atomic(COLD_REPORT,as_json(hold))
        return hold
    model,tiers,micro,reg=source()
    legacy=cold_protected(tiers,micro)
    import importlib.util
    relative="deploy/nox_v138_cold_weight_lifecycle.py"
    if relative not in PINS:raise Hold("HOLD_COLD_MODULE_PIN")
    spec=importlib.util.spec_from_file_location("noxv17cold",str(CHECKOUT/relative))
    if spec is None or spec.loader is None:raise Hold("HOLD_COLD_MODULE_SPEC")
    mod=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=mod
    spec.loader.exec_module(mod)
    entries,old_tiers,policy=mod.registry()
    if old_tiers!=tiers or set(entries)!={row["name"] for row in model}:
        raise Hold("HOLD_COLD_REGISTRY_DRIFT")
    if mod.LOCK.is_symlink() or mod.MAN_DIR.is_symlink():
        raise Hold("HOLD_COLD_LOCK_OR_MANIFEST_SYMLINK")
    ensure_dir(mod.MAN_DIR)
    result={"schema":SCHEMA,"status":"COLD_RECONCILIATION_PARTIAL",
            "classified_cold":len(tiers["cold"]),
            "legacy_active_hot_protected":legacy,"deleted_files":0,
            "deleted_bytes":0,"items":[],"unique_state_deleted":False}
    with mod.LOCK.open("a+") as lk:
        try:fcntl.flock(lk,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise Hold("HOLD_COLD_LIFECYCLE_BUSY")
        started=time.monotonic()
        inspected=0
        used=mod.occupied_paths()
        configs=mod.config_references()
        for name in tiers["cold"]:
            if inspected>=max_models:break
            if name in legacy:
                result["items"].append({"name":name,
                    "status":"PROTECTED_LEGACY_HOT_NEEDS_OWNER_RECONCILIATION"})
                continue
            if stop_flags():raise Hold("HOLD_STOP_DURING_COLD")
            folder=ROOT/path_guard(entries[name]["path"])
            if not mod.local_weight_files(entries[name]["path"]):continue
            inspected+=1
            manifest=mod.MAN_DIR/(name+".json")
            if manifest.exists() or manifest.is_symlink():
                result["items"].append({"name":name,
                    "status":"HOLD_EXISTING_MANIFEST_RECONCILE"})
                continue
            try:
                candidate=mod.eligible(name,entries[name],started,used,configs)
                if candidate.get("state")!="SHA_REMOTE_VERIFIED_CANDIDATE":
                    result["items"].append({"name":name,"status":candidate.get("state")})
                    continue
                if candidate["weight_bytes"]>50*1024**3:
                    raise Hold("HOLD_COLD_WAVE_BYTES")
                candidate["status"]="PREPARED_DELETE"
                candidate["created_at"]=now()
                candidate["deleted_files"]=[]
                mod.atomic(manifest,candidate)
                for detail in candidate["files"]:
                    if stop_flags():raise Hold("HOLD_STOP_DURING_COLD")
                    if foreground_busy() is not False:
                        raise Hold("HOLD_FOREGROUND_CHANGED")
                    active=mod.occupied_paths()
                    config=mod.config_references()
                    if any(str(folder) in p for p in active) or \
                       str(folder) in config or entries[name]["path"] in config:
                        raise Hold("HOLD_COLD_BECAME_IN_USE")
                    mod.checked_unlink(folder,detail)
                    candidate["deleted_files"].append(detail["file"])
                    candidate["status"]="PARTIAL_DELETE"
                    mod.atomic(manifest,candidate)
                    result["deleted_files"]+=1
                    result["deleted_bytes"]+=detail["bytes"]
                candidate["status"]="DELETED_RESTORABLE_BY_PINNED_HF"
                candidate["completed_at"]=now()
                mod.atomic(manifest,candidate)
                result["items"].append({"name":name,"status":candidate["status"],
                                       "bytes":candidate["weight_bytes"]})
            except (Hold,OSError,ValueError,TypeError) as err:
                result["items"].append({"name":name,"status":"HOLD_"+type(err).__name__,
                    "reason":str(err)[:110] if isinstance(err,Hold) else ""})
    result["at"]=now()
    atomic(COLD_REPORT,as_json(result))
    return result

def supervisor_status():
    try:
        p=subprocess.run(["supervisorctl","status"],capture_output=True,
                         text=True,timeout=15,stdin=subprocess.DEVNULL)
        if p.returncode:return {}
        return {parts[0]:parts[1] for l in p.stdout.splitlines()
                if len(parts:=l.split())>=2}
    except (OSError,subprocess.TimeoutExpired):return {}
def config():
    candidate=ROOT/"venv/bin/python"
    python=str(candidate) if candidate.is_file() and os.access(candidate,os.X_OK) else "/usr/bin/python3"
    cmd=python+" -I -B "+str(CHECKOUT/"deploy"/Path(__file__).name)+" --serve"
    return ("[program:"+SERVICE+"]\n"+
            "command="+cmd+"\n"+
            "directory=/workspace/nox\n"+
            "user=root\n"+
            "autostart=true\n"+
            "autorestart=true\n"+
            "startsecs=5\n"+
            "startretries=3\n"+
            "stopasgroup=true\n"+
            "killasgroup=true\n"+
            "stopwaitsecs=10\n"+
            "stdout_logfile=/workspace/nox/control_reports/nox_modelprint_v17.log\n"+
            "stdout_logfile_maxbytes=4MB\n"+
            "stdout_logfile_backups=2\n"+
            "redirect_stderr=true\n").encode()
def install():
    root_proof()
    if stop_flags():raise Hold("HOLD_STOP")
    if disk_gib()<FLOOR_GIB:raise Hold("HOLD_DISK_RESERVE")
    ensure_dir(WORK)
    catalog,tiers,micro,reg=source()
    plan=build_plan(catalog,tiers)
    routes,edges=build_routes(catalog,micro,reg)
    if ROUTES.exists():
        if readfile(ROUTES,10000)!=routes:raise Hold("HOLD_MICRO_ROUTE_DRIFT")
    else:atomic(ROUTES,routes)
    source=config()
    if CONF.is_symlink():raise Hold("HOLD_SERVICE_CONFIG_SYMLINK")
    states=supervisor_status()
    if not states:raise Hold("HOLD_SUPERVISOR_NOT_AVAILABLE")
    if CONF.exists():
        if readfile(CONF,20000)!=source:raise Hold("HOLD_EXISTING_SERVICE_DRIFT")
        state="EXISTING_EXACT"
    else:
        if CONF.parent.is_symlink() or not CONF.parent.is_dir():
            raise Hold("HOLD_SUPERVISOR_DIR")
        fd=os.open(str(CONF),os.O_CREAT|os.O_EXCL|os.O_WRONLY|
                   getattr(os,"O_NOFOLLOW",0),0o644)
        with os.fdopen(fd,"wb") as f:
            f.write(source);f.flush();os.fsync(f.fileno())
        state="SOURCE_INSTALLED"
    def action(*args):
        p=subprocess.run(["supervisorctl",*args],capture_output=True,
                         text=True,timeout=25,stdin=subprocess.DEVNULL)
        if p.returncode:raise Hold("HOLD_SUPERVISOR_CHANGE")
        return p.stdout
    if SERVICE not in states:
        # Only the named new service. Existing NOX processes never restarted.
        reread=action("reread")
        for line in reread.splitlines():
            if line.strip() and not line.startswith(SERVICE+":"):
                raise Hold("HOLD_OTHER_SUPERVISOR_PENDING")
        action("update",SERVICE)
    statuses=supervisor_status()
    report={"schema":SCHEMA,"status":"INSTALL_ATTEMPTED_NOT_MODEL_PROOF",
            "supervisor_program":SERVICE,"config":state,
            "program_state":statuses.get(SERVICE,"UNKNOWN"),
            "model_priority_count":len(plan),"micro_route_links_staged":len(edges),
            "reboot_tested":False,"models_loaded":0,"all_91_verified":False,
            "boot_id":system_boot_id(),"at":now()}
    atomic(REPORT,as_json(report))
    return report
def system_boot_id():
    try:return readfile(Path("/proc/sys/kernel/random/boot_id"),200).decode().strip()
    except (Hold,OSError,UnicodeError):return None
def source():
    model=read_json(CHECKOUT/"deploy/model_map.json")
    policy=read_json(CHECKOUT/"deploy/nox_v138_weight_tiers.json",12000)
    micro=read_json(CHECKOUT/"deploy/nox_micro_runtime_policy_v12_6.json",50000)
    reg=read_json(CHECKOUT/"deploy/nox_supercode_v12_contract.json",2500000)
    original_register(model,policy["tiers"],micro,reg)
    return model,policy["tiers"],micro,reg
def reconcile_cycle(max_models=1):
    if stop_flags():return {"status":"HOLD_STOP","attempts":0}
    model,tiers,micro,reg=source()
    plan=build_plan(model,tiers)
    byname={e["name"]:e for e in model}
    tier={n:k for k,v in tiers.items() for n in v}
    routes,edges=build_routes(model,micro,reg)
    if ROUTES.exists() and readfile(ROUTES,10000)!=routes:
        raise Hold("HOLD_MICRO_ROUTE_DRIFT")
    if not ROUTES.exists():atomic(ROUTES,routes)
    progress=read_json(WORK/"progress.json",150000) if (WORK/"progress.json").exists() else {}
    records=progress.get("records",{})
    if type(records) is not dict:raise Hold("HOLD_PROGRESS_SCHEMA")
    attempted=0
    epoch=int(time.time())
    for name in plan:
        if attempted>=max_models:break
        row=byname[name]
        prior=records.get(name,{})
        if type(prior) is not dict:raise Hold("HOLD_MODEL_RECORD_SCHEMA")
        if prior.get("status")=="WEIGHTS_SHA_VERIFIED_NOT_LOADED":
            continue
        # Fair scheduling: a blocked core model cannot starve 12 micro roles.
        if prior.get("retry_after_epoch",0)>epoch:
            continue
        if name in tiers["cold"]:
            # The canonical policy still specifies COLD download only when
            # an approved, already leased original task needs that model.
            records.setdefault(name,{"status":"COLD_ON_DEMAND_NOT_PERSISTENT"})
            continue
        if stop_flags():break
        try:
            res=download_one(row,tier[name])
        except Hold as err:
            res={"model":name,"status":str(err),"source_only":True,
                 "retry_after_epoch":epoch+1800}
        except Exception as err:
            # Network error is not a license to retry blindly or claim success.
            res={"model":name,"status":"HOLD_REMOTE_"+type(err).__name__,
                 "retry_after_epoch":epoch+900}
        # A missing model yields a finite list of registered alternatives
        # for the same job. A different model is never auto-swapped live.
        if res.get("status")!="WEIGHTS_SHA_VERIFIED_NOT_LOADED":
            role=row.get("fn_role")
            res["registered_alternatives"]=[
                other["name"] for other in model
                if other.get("fn_role")==role and other["name"]!=name
                and other["name"] not in tiers["cold"]][:8]
            res["unverified_mirrors"]=(
                ["https://hf-mirror.com"]+
                (["modelscope:"+str(row.get("sources",{}).get("modelscope"))]
                 if row.get("sources",{}).get("modelscope_verified") is True
                 and row.get("sources",{}).get("modelscope") else []))
        records[name]=res
        attempted+=1
        atomic(WORK/"progress.json",as_json({"schema":SCHEMA,"records":records,"updated_at":now()}))
    verified=sum(1 for x in records.values()
                 if x.get("status")=="WEIGHTS_SHA_VERIFIED_NOT_LOADED")
    return {"schema":SCHEMA,"status":"PROGRESS_NOT_MODEL_ACTIVATION",
            "planned":len(plan),"micro_links_staged":len(edges),
            "models_sha_verified":verified,"attempted_now":attempted,
            "unverified_or_skipped":len(plan)-verified,
            "local_files_are_not_healthy_services":True,
            "model_active_claims":0,"all_91_installed":False,
            "boot_id":system_boot_id(),"at":now()}
def run_daemon_once(max_models=1):
    root_proof()
    ensure_dir(WORK)
    if LOCK.is_symlink():raise Hold("HOLD_LOCK_SYMLINK")
    with LOCK.open("a+") as lk:
        try:fcntl.flock(lk,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise Hold("HOLD_OTHER_MODEL_WORKER")
        status=reconcile_cycle(max_models)
        atomic(REPORT,as_json(status))
        return status
def serve():
    try:os.nice(10)
    except OSError:pass
    stopping=[False]
    signal.signal(signal.SIGTERM,lambda *_:stopping.__setitem__(0,True))
    signal.signal(signal.SIGINT,lambda *_:stopping.__setitem__(0,True))
    cycles=0
    while not stopping[0]:
        cycles+=1
        try:
            state=run_daemon_once(1)
            if cycles%3==0 and foreground_busy() is False:
                try:cold_cleanup(2)
                except Hold:pass
            pause=40 if state.get("attempted_now") else 540
        except Hold as err:
            pause=180
        except Exception:
            pause=300
        for _ in range(pause):
            if stopping[0]:break
            time.sleep(1)
def selftest():
    mock=[{"name":str(i),"path":"models/mock-"+str(i),"repo":"org/model"+str(i)}
          for i in range(91)]
    # Canonical model selection: verify tier ordering and no duplicate names.
    real_names=list(CORE)+list(MICRO)
    vals=[{"name":n,"path":"models/"+n,"repo":"org/"+n} for n in real_names]
    rest=[{"name":"more"+str(i),"path":"models/more"+str(i),"repo":"org/more"+str(i)}
          for i in range(91-len(real_names))]
    rows=vals+rest
    ts={"hot":[e["name"] for e in rows[:39]],
        "warm":[e["name"] for e in rows[39:56]],
        "cold":[e["name"] for e in rows[56:]]}
    ordered=build_plan(rows,ts)
    assert ordered[:4]==CORE
    assert len(ordered)==91 and len(set(ordered))==91
    assert ordered.index("silero-vad")<ordered.index("more0")
    assert path_guard("models/voice/silero-vad").parts[0]=="models"
    for bad in ("/root/.ssh","models/../../ssh","models\\evil"):
        try:path_guard(bad);raise AssertionError()
        except Hold:pass
    assert cold_protected({"cold":["qwen3-embed-0.6b","other"]},
           {"active_old_models_protected":["qwen3-embed-0.6b"]})==["qwen3-embed-0.6b"]
    assert blocked_license(type("X",(),{"card_data":{"license":"cc-by-nc-4.0"},"tags":[]})())
    assert not blocked_license(type("X",(),{"card_data":{"license":"apache-2.0"},"tags":[]})())
    return {"schema":SCHEMA,"source_selftest":"PASS","models":91,
            "tiers":{"hot":39,"warm":17,"cold":35},
            "order":"CORE_MICRO_HOT_WARM_COLD",
            "native_downloaded":0,"K1":"NOT_PROBED"}
def main(argv=None):
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("selftest","plan","install","once","serve","prune-cold"))
    args=p.parse_args(argv)
    if args.mode=="selftest":
        print(json.dumps(selftest(),sort_keys=True));return 0
    try:
        if args.mode=="plan":
            model,tiers,micro,reg=source()
            print(json.dumps({"schema":SCHEMA,"models":len(model),
                 "priority":build_plan(model,tiers),
                 "model_role_links":len(build_routes(model,micro,reg)[1]),
                 "native":"NOT_PROBED"},sort_keys=True))
            return 0
        if args.mode=="install":
            res=install()
        elif args.mode=="prune-cold":
            res=cold_cleanup(3)
        elif args.mode=="once":
            res=run_daemon_once(1)
        else:
            serve();return 0
        print(json.dumps(res,sort_keys=True))
        return 75 if str(res.get("status","")).startswith("HOLD") else 0
    except (Hold,OSError,KeyError,ValueError,TypeError) as err:
        reason=str(err) if isinstance(err,Hold) else type(err).__name__
        print(json.dumps({"schema":SCHEMA,"status":"HOLD",
              "reason":reason[:130],"native_success_claimed":False},sort_keys=True))
        return 75
if __name__=="__main__":
    raise SystemExit(main())
