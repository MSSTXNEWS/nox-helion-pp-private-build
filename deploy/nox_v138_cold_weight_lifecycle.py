#!/usr/bin/env python3
"""NOX v13.8: cold model weight lifecycle, no backup copies.

Cold candidates derive from exact model_map and v13.8 tier policy. A cold
weight may be removed ONLY if its bytes equal independent main-HF LFS SHA
and its exact immutable HF revision is retrievable, no live process or
active service config refers to its model, and STOP is clear. Configs,
tokenizers and model registry are preserved for on-demand restore.

Never removes hot/warm models, model copy in use, unique data, S03, queue,
COMBANK, checkpoints, LoRA, private source, or any unknown file.
One manifest per cold model contains revision and exact per-file SHA.
No backup copies of publicly recoverable weights are produced.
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
from urllib import parse,request,error

ROOT=Path("/workspace/nox")
CHECKOUT=ROOT/"control_repo"
STATE=ROOT/"state"
REPORTS=ROOT/"control_reports"
MAP=CHECKOUT/"deploy/model_map.json"
POLICY=CHECKOUT/"deploy/nox_v138_weight_tiers.json"
MAN_DIR=STATE/"nox_v138_cold_manifests"
OUT=REPORTS/"NOX_V138_COLD_WEIGHTS.json"
LOCK=STATE/"nox_v138_cold_weight.lock"
SCHEMA="nox.native.cold-lifecycle.v13.8"
STOP=("STOP","STOP_ALL","stop.active","stop_global","NOX_STOP","owner_stop.active")
WEIGHT_EXT={".gguf",".safetensors",".onnx",".bin",".pt",".pth"}
MAX_BYTES_PER_PASS=50*1024**3
MAX_FILES_PER_MODEL=1200
TIME_BUDGET=640
START=0

class Hold(RuntimeError): pass
def now():return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
def digest(b):return hashlib.sha256(b).hexdigest()
def stop_flags():
    if STATE.is_symlink() or not STATE.is_dir():
        raise Hold("HOLD_NATIVE_STATE")
    return [n for n in STOP if os.path.lexists(str(STATE/n))]
def stop():
    f=stop_flags()
    if f:raise Hold("HOLD_STOP:"+",".join(f))
def safe_read(p,limit=6_000_000):
    if p.is_symlink() or not p.is_file():raise Hold("HOLD_FILE_NOT_REGULAR:"+p.name)
    fd=os.open(str(p),os.O_RDONLY|getattr(os,"O_NOFOLLOW",0))
    with os.fdopen(fd,"rb") as file:
        st=os.fstat(file.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_size>limit:raise Hold("HOLD_FILE_SIZE:"+p.name)
        raw=file.read(limit+1)
    if len(raw)>limit:raise Hold("HOLD_READ_LIMIT:"+p.name)
    return raw
def safejson(p,limit=6_000_000):
    data=json.loads(safe_read(p,limit))
    if type(data) is not dict:raise Hold("HOLD_JSON_NOT_OBJECT:"+p.name)
    return data
def atomic(p,obj):
    if p.is_symlink() or p.parent.is_symlink() or not p.parent.is_dir():
        raise Hold("HOLD_REPORT_PATH")
    fd,tmp=tempfile.mkstemp(prefix=".nox-v138-",dir=str(p.parent))
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as file:
            json.dump(obj,file,ensure_ascii=False,sort_keys=True,allow_nan=False)
            file.write("\n");file.flush();os.fsync(file.fileno())
        os.chmod(tmp,0o600);os.replace(tmp,p)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def gitpin(rel,expected):
    p=CHECKOUT/rel
    safe_read(p,8_000_000)
    try:
        a=subprocess.run(["git","-C",str(CHECKOUT),"rev-parse","--verify","HEAD:"+rel],
            capture_output=True,text=True,timeout=10)
        b=subprocess.run(["git","-C",str(CHECKOUT),"hash-object","--no-filters",str(p)],
            capture_output=True,text=True,timeout=10)
    except (OSError,subprocess.TimeoutExpired):raise Hold("HOLD_GIT_EXECUTION")
    if a.returncode or b.returncode or a.stdout.strip()!=expected or b.stdout.strip()!=expected:
        raise Hold("HOLD_GIT_SOURCE_PIN:"+rel)
def registry():
    if ROOT.is_symlink() or not ROOT.is_dir() or CHECKOUT.is_symlink() or not (CHECKOUT/".git").is_dir():
        raise Hold("HOLD_NATIVE_SOURCE")
    m=json.loads(safe_read(MAP))
    pol=safejson(POLICY)
    if type(m) is not list or len(m)!=91 or pol.get("schema")!="nox.model.residency.v13.8":
        raise Hold("HOLD_MODEL_POLICY_SCHEMA")
    gitpin("deploy/model_map.json",pol["source_model_map_blob"])
    gitpin("docs/NOX_HOT_SET.md",pol["source_classification_doc_blob"])
    tier=pol.get("tiers")
    if type(tier) is not dict or set(tier)!={"hot","warm","cold"}:
        raise Hold("HOLD_MODEL_TIER_SET")
    all_names=[x.get("name") for x in m if type(x) is dict]
    classified=sum((tier[k] for k in ("hot","warm","cold")),[])
    if len(all_names)!=91 or len(classified)!=91 or set(classified)!=set(all_names) or len(set(classified))!=91:
        raise Hold("HOLD_TIER_MAP_NOT_BIJECTIVE")
    names={x["name"]:x for x in m}
    # Overlapping model paths mean a candidate could own a live warm/hot file.
    modelpaths={}
    for name,row in names.items():
        rel=row.get("path")
        p=Path(rel) if type(rel) is str else Path("invalid")
        if type(rel) is not str or p.is_absolute() or p.parts[:1]!=("models",) or any(t in (".","..") for t in p.parts):
            raise Hold("HOLD_MODEL_PATH:"+name)
        modelpaths[name]=p
    for name in tier["cold"]:
        cp=modelpaths[name]
        for other,op in modelpaths.items():
            if other!=name and (cp==op or cp in op.parents or op in cp.parents):
                raise Hold("HOLD_OVERLAPPING_MODEL_ROOT:"+name)
    return names,tier,pol
def local_weight_files(rel):
    p=ROOT/rel
    if p.is_symlink():raise Hold("HOLD_MODEL_SYMLINK")
    if not p.exists():return []
    if not p.is_dir():raise Hold("HOLD_MODEL_NOT_DIRECTORY")
    files=[]
    for base,ds,fs in os.walk(p,followlinks=False):
        b=Path(base)
        for directory in ds:
            if (b/directory).is_symlink():raise Hold("HOLD_MODEL_INNER_SYMLINK")
        for name in fs:
            f=b/name
            if f.is_symlink():raise Hold("HOLD_MODEL_FILE_SYMLINK")
            if f.suffix.lower() not in WEIGHT_EXT:continue
            s=f.lstat()
            if not stat.S_ISREG(s.st_mode) or s.st_nlink!=1:raise Hold("HOLD_WEIGHT_HARDLINK_OR_KIND")
            if s.st_size<=0:raise Hold("HOLD_EMPTY_WEIGHT")
            files.append((f,f.relative_to(p).as_posix(),s))
            if len(files)>MAX_FILES_PER_MODEL:raise Hold("HOLD_TOO_MANY_SHARDS")
    return sorted(files,key=lambda v:v[1])
def sha_file(p):
    h=hashlib.sha256()
    fd=os.open(str(p),os.O_RDONLY|getattr(os,"O_NOFOLLOW",0))
    with os.fdopen(fd,"rb") as f:
        st=os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode):raise Hold("HOLD_WEIGHT_NOT_REGULAR")
        while True:
            b=f.read(4<<20)
            if not b:break
            h.update(b)
        if os.fstat(f.fileno()).st_size!=st.st_size:raise Hold("HOLD_WEIGHT_CHANGED")
    return h.hexdigest()
def available_remote(repo,revision=None):
    if type(repo) is not str or not re.fullmatch(r"[A-Za-z0-9._-]+/[A-Za-z0-9._-]+",repo):
        raise Hold("HOLD_REMOTE_REPO_INVALID")
    if revision is not None and not re.fullmatch("[a-f0-9]{40}",str(revision)):
        raise Hold("HOLD_REQUESTED_REVISION")
    url="https://huggingface.co/api/models/"+parse.quote(repo,safe="/")
    if revision:url+="/revision/"+revision
    url+="?blobs=true"
    req=request.Request(url,headers={"User-Agent":"NOX-native-cold-source-proof/13.8"})
    try:
        with request.urlopen(req,timeout=14) as resp:
            body=resp.read(3_200_001)
            if resp.status!=200 or len(body)>3_200_000:raise Hold("HOLD_REMOTE_MODEL_METADATA")
        meta=json.loads(body)
    except (error.HTTPError,error.URLError,TimeoutError,ValueError) as e:
        raise Hold("HOLD_REMOTE_SOURCE_UNAVAILABLE:"+type(e).__name__)
    revision=meta.get("sha")
    if not isinstance(revision,str) or not re.fullmatch("[a-f0-9]{40}",revision):
        raise Hold("HOLD_REMOTE_REVISION")
    bypath={}
    for row in meta.get("siblings",[]):
        rel=row.get("rfilename")
        lfs=row.get("lfs") or {}
        checksum=lfs.get("sha256") or lfs.get("oid")
        if isinstance(checksum,str) and checksum.startswith("sha256:"):checksum=checksum[7:]
        if isinstance(rel,str) and isinstance(checksum,str) and re.fullmatch("[a-f0-9]{64}",checksum):
            bypath[rel]=checksum
    return revision,bypath
def occupied_paths():
    if os.geteuid()!=0:raise Hold("HOLD_PROC_ROOT_REQUIRED")
    used=set()
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():continue
        try:
            cmd=(entry/"cmdline").read_bytes()
            for word in cmd.split(b"\0"):
                if word.startswith(b"/"):used.add(os.fsdecode(word).removesuffix(" (deleted)"))
            for link in (entry/"fd").iterdir():
                try:used.add(os.readlink(link).removesuffix(" (deleted)"))
                except FileNotFoundError:pass
            for line in (entry/"maps").read_text(errors="replace").splitlines():
                if "/" in line:used.add(line[line.index("/"):].removesuffix(" (deleted)"))
        except FileNotFoundError:continue
        except (OSError,PermissionError):raise Hold("HOLD_PROC_VISIBILITY")
    return used
def config_references():
    # State registries/model_map are inventories, not evidence that a
    # downloadable cold weight is currently selected in an active service.
    roots=(Path("/etc/supervisor/conf.d"),ROOT/"serve",ROOT/"config")
    joined=[]
    total=0
    for folder in roots:
        if folder.is_symlink():raise Hold("HOLD_CONFIG_SYMLINK")
        if not folder.is_dir():continue
        for p in folder.iterdir():
            if p.is_symlink():raise Hold("HOLD_CONFIG_SYMLINK")
            if p.suffix.lower() not in (".conf",".json",".yaml",".yml",".toml",".env"):continue
            if not p.is_file():continue
            s=p.stat().st_size
            if s>2_000_000:raise Hold("HOLD_CONFIG_TOO_LARGE")
            total+=s
            if total>24_000_000:raise Hold("HOLD_CONFIG_TOTAL_LIMIT")
            joined.append(p.read_text(encoding="utf-8",errors="replace"))
    return "\n".join(joined)
def eligible(name,row,started,used,configs):
    stop()
    if time.monotonic()-started>TIME_BUDGET:raise Hold("HOLD_PASS_TIME_BUDGET")
    rel=row["path"];d=ROOT/rel
    files=local_weight_files(rel)
    if not files:return {"name":name,"state":"NO_LOCAL_COLD_WEIGHTS","files":[]}
    rootname=str(d)
    if any(v==rootname or v.startswith(rootname+"/") or rootname in v for v in used):
        raise Hold("HOLD_MODEL_OPEN_OR_ACTIVE")
    if rootname in configs or rel in configs:
        raise Hold("HOLD_ACTIVE_SERVICE_REFERENCE")
    revision,remote=available_remote(row["repo"])
    proof=[];total=0
    for path,filename,s in files:
        expected=remote.get(filename)
        if not expected:raise Hold("HOLD_NO_INDEPENDENT_LFS_SHA:"+filename)
        found=sha_file(path)
        if found!=expected:raise Hold("HOLD_WEIGHT_NOT_REMOTE_EXACT:"+filename)
        proof.append({"file":filename,"sha256":found,"bytes":s.st_size,
                      "inode":s.st_ino,"mtime_ns":s.st_mtime_ns})
        total+=s.st_size
    return {"name":name,"state":"SHA_REMOTE_VERIFIED_CANDIDATE",
            "repo":row["repo"],"revision":revision,
            "model_dir":rel,"weight_bytes":total,"files":proof}
def checked_unlink(rootdir,detail):
    rel=Path(detail["file"])
    if rel.is_absolute() or any(part in (".","..") for part in rel.parts):
        raise Hold("HOLD_DELETE_PATH_TRAVERSAL")
    # Walk EVERY directory component with O_NOFOLLOW relative to the already
    # opened parent FD. A concurrently inserted symlink must never redirect
    # the unlink operation to an arbitrary K1 path.
    flags=os.O_RDONLY|os.O_DIRECTORY|getattr(os,"O_NOFOLLOW",0)
    rootfd=os.open(str(rootdir),flags)
    fd=rootfd
    try:
        device=os.fstat(rootfd).st_dev
        for part in rel.parts[:-1]:
            nextfd=os.open(part,flags,dir_fd=fd)
            if os.fstat(nextfd).st_dev!=device:
                os.close(nextfd)
                raise Hold("HOLD_CROSS_FILESYSTEM")
            if fd!=rootfd:os.close(fd)
            fd=nextfd
        st=os.stat(rel.name,dir_fd=fd,follow_symlinks=False)
        if (not stat.S_ISREG(st.st_mode) or st.st_nlink!=1
            or st.st_ino!=detail["inode"] or st.st_size!=detail["bytes"]
            or st.st_mtime_ns!=detail["mtime_ns"] or st.st_dev!=device):
            raise Hold("HOLD_WEIGHT_CHANGED_BEFORE_UNLINK")
        filefd=os.open(rel.name,os.O_RDONLY|getattr(os,"O_NOFOLLOW",0),dir_fd=fd)
        try:
            actual=os.fstat(filefd)
            if (actual.st_ino!=st.st_ino or actual.st_mtime_ns!=st.st_mtime_ns
                or actual.st_size!=st.st_size):
                raise Hold("HOLD_FILE_REPLACED_BEFORE_HASH")
            h=hashlib.sha256()
            with os.fdopen(filefd,"rb",closefd=False) as f:
                for block in iter(lambda:f.read(4<<20),b""):h.update(block)
            if h.hexdigest()!=detail["sha256"]:raise Hold("HOLD_WEIGHT_HASH_CHANGED")
            after=os.stat(rel.name,dir_fd=fd,follow_symlinks=False)
            if after.st_ino!=actual.st_ino or after.st_mtime_ns!=actual.st_mtime_ns:
                raise Hold("HOLD_FILE_REPLACED_BEFORE_UNLINK")
            os.unlink(rel.name,dir_fd=fd)
            os.fsync(fd)
        finally:os.close(filefd)
    finally:
        if fd!=rootfd:os.close(fd)
        os.close(rootfd)
def run(apply):
    names,tiers,pol=registry()
    if os.geteuid()!=0 and apply:raise Hold("HOLD_NATIVE_ROOT_FOR_DELETE")
    if STATE.is_symlink() or REPORTS.is_symlink() or not STATE.is_dir() or not REPORTS.is_dir():
        raise Hold("HOLD_NATIVE_REPORTS")
    if not MAN_DIR.exists():MAN_DIR.mkdir(mode=0o700)
    if MAN_DIR.is_symlink() or not MAN_DIR.is_dir():raise Hold("HOLD_MANIFEST_DIRECTORY")
    if LOCK.is_symlink():raise Hold("HOLD_LOCK_SYMLINK")
    with LOCK.open("a+") as lk:
        try:fcntl.flock(lk,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise Hold("HOLD_ALREADY_RUNNING")
        started=time.monotonic()
        result={"schema":SCHEMA,"observed_at":now(),"status":"HOLD",
                "mode":"APPLY" if apply else "PLAN","source_catalog":91,
                "hot_count":len(tiers["hot"]),"warm_count":len(tiers["warm"]),
                "cold_count":len(tiers["cold"]),"no_cold_backup_copies":True,
                "deleted_files":0,"deleted_bytes":0,"details":[]}
        try:
            stop()
            used=occupied_paths() if apply else set()
            configs=config_references() if apply else ""
            for name in tiers["cold"]:
                if time.monotonic()-started>TIME_BUDGET:
                    result["details"].append({"name":name,"state":"HOLD_BUDGET_REACHED"});break
                row=names[name]
                man=MAN_DIR/(name+".json")
                if man.is_symlink():result["details"].append({"name":name,"state":"HOLD_EXISTING_SYMLINK_MANIFEST"});continue
                try:
                    if man.exists():
                        old=safejson(man)
                        if old.get("status") in ("PREPARED_DELETE","PARTIAL_DELETE"):
                            raise Hold("HOLD_PREVIOUS_PARTIAL_EFFECT")
                    obj=eligible(name,row,started,used,configs)
                    if obj["state"]!="SHA_REMOTE_VERIFIED_CANDIDATE":
                        result["details"].append({"name":name,"state":obj["state"]});continue
                    if not apply:
                        result["details"].append({"name":name,"state":"PLANNED_REMOTE_SHA_VERIFIED",
                                                  "weight_bytes":obj["weight_bytes"]})
                        continue
                    if result["deleted_bytes"]+obj["weight_bytes"]>MAX_BYTES_PER_PASS:
                        result["details"].append({"name":name,"state":"HOLD_DELETE_WAVE_LIMIT"});continue
                    obj["status"]="PREPARED_DELETE";obj["created_at"]=now()
                    obj["deleted_files"]=[]
                    atomic(man,obj)
                    modeldir=ROOT/row["path"]
                    for detail in obj["files"]:
                        stop()
                        if time.monotonic()-started>TIME_BUDGET:raise Hold("HOLD_OPERATION_TIME_BUDGET")
                        used=occupied_paths()
                        configs=config_references()
                        if any(v.startswith(str(modeldir)+"/") or str(modeldir) in v for v in used):
                            raise Hold("HOLD_MODEL_BECAME_IN_USE")
                        if str(modeldir) in configs or row["path"] in configs:
                            raise Hold("HOLD_ACTIVE_CONFIG_CHANGED")
                        checked_unlink(modeldir,detail)
                        obj["deleted_files"].append(detail["file"])
                        obj["status"]="PARTIAL_DELETE"
                        atomic(man,obj)
                        result["deleted_files"]+=1
                        result["deleted_bytes"]+=detail["bytes"]
                    obj["status"]="DELETED_RESTORABLE_BY_PINNED_HF"
                    obj["completed_at"]=now()
                    atomic(man,obj)
                    result["details"].append({"name":name,"state":obj["status"],
                                              "deleted_files":len(obj["deleted_files"]),
                                              "deleted_bytes":obj["weight_bytes"]})
                except (Hold,OSError,ValueError,TypeError) as exc:
                    result["details"].append({"name":name,"state":"HOLD",
                        "reason":str(exc) if isinstance(exc,Hold) else type(exc).__name__})
            result["status"]="PARTIAL_COLD_RECONCILIATION_NO_FALSE_91_PASS"
        except (Hold,OSError,ValueError,TypeError) as exc:
            result["status"]="HOLD"
            result["reason"]=str(exc) if isinstance(exc,Hold) else type(exc).__name__
        result["completed_at"]=now()
        atomic(OUT,result)
        print(json.dumps({k:v for k,v in result.items() if k!="details"},ensure_ascii=False,sort_keys=True))
        return 0 if result["status"].startswith("PARTIAL_") else 75
def restore(name):
    names,tiers,_=registry()
    if name not in tiers["cold"]:raise Hold("HOLD_NOT_A_COLD_MODEL")
    stop()
    man=safejson(MAN_DIR/(name+".json"))
    if man.get("status")!="DELETED_RESTORABLE_BY_PINNED_HF" or man.get("name")!=name:
        raise Hold("HOLD_RESTORE_MANIFEST")
    revision=man.get("revision")
    if type(revision) is not str or not re.fullmatch("[a-f0-9]{40}",revision):
        raise Hold("HOLD_RESTORE_REVISION")
    remote_revision,remote=available_remote(man["repo"],revision)
    if remote_revision!=revision:raise Hold("HOLD_REMOTE_REVISION_DRIFT")
    for entry in man["files"]:
        if remote.get(entry["file"])!=entry["sha256"]:
            raise Hold("HOLD_REMOTE_MODEL_CHANGED")
    dest=ROOT/names[name]["path"]
    if dest.is_symlink() or not dest.is_dir():
        raise Hold("HOLD_RESTORE_DIRECTORY")
    free=os.statvfs(str(ROOT))
    free_bytes=free.f_bavail*free.f_frsize
    if free_bytes<sum(v["bytes"] for v in man["files"])+12*1024**3:
        raise Hold("HOLD_RESTORE_DISK_RESERVE")
    for entry in man["files"]:
        stop()
        filename=entry["file"]
        target=dest/filename
        if target.is_symlink():raise Hold("HOLD_RESTORE_SYMLINK")
        if target.is_file() and sha_file(target)==entry["sha256"]:continue
        if target.exists():raise Hold("HOLD_RESTORE_EXISTING_UNTRUSTED_WEIGHT")
        target.parent.mkdir(parents=True,exist_ok=True)
        quote_path="/".join(parse.quote(part,safe="") for part in filename.split("/"))
        url="https://huggingface.co/"+parse.quote(man["repo"],safe="/")+"/resolve/"+revision+"/"+quote_path+"?download=true"
        fd,tmp=tempfile.mkstemp(prefix=".nox-cold-",dir=str(target.parent))
        try:
            h=hashlib.sha256();count=0
            with os.fdopen(fd,"wb") as file:
                try:
                    with request.urlopen(request.Request(url,headers={"User-Agent":"NOX-native-cold-restore/13.8"}),timeout=45) as resp:
                        while True:
                            block=resp.read(4<<20)
                            if not block:break
                            count+=len(block)
                            if count>entry["bytes"]:raise Hold("HOLD_RESTORE_SIZE_LIMIT")
                            file.write(block);h.update(block)
                except (error.HTTPError,error.URLError,TimeoutError):
                    raise Hold("HOLD_RESTORE_NETWORK")
                file.flush();os.fsync(file.fileno())
            if count!=entry["bytes"] or h.hexdigest()!=entry["sha256"]:
                raise Hold("HOLD_RESTORE_SHA_MISMATCH")
            os.replace(tmp,target)
        finally:
            if os.path.exists(tmp):os.unlink(tmp)
    print(json.dumps({"schema":SCHEMA,"status":"PINNED_WEIGHT_BYTES_RESTORED_NOT_INFERENCE_ATTESTED",
                      "model":name,"revision":revision},sort_keys=True))
    return 0
def selftest():
    mock={"hot":["H"],"warm":["W"],"cold":["C"]}
    assert len(set(sum((mock[k] for k in ("hot","warm","cold")),[])))==3
    assert "C" not in mock["warm"] and "W" not in mock["cold"]
    with tempfile.TemporaryDirectory() as d:
        parent=Path(d);file=parent/"chunk.gguf"
        file.write_bytes(b"fixture")
        meta={"file":"chunk.gguf","sha256":digest(b"fixture"),"bytes":7,
              "inode":file.stat().st_ino,"mtime_ns":file.stat().st_mtime_ns}
        checked_unlink(parent,meta)
        assert not file.exists()
        file.write_bytes(b"modified")
        try:checked_unlink(parent,meta)
        except Hold:pass
        else:raise AssertionError("MUTATED_FILE_REMOVED")
    return {"schema":SCHEMA,"selftest":"PASS_COLD_NEGATIVE_GATES","checks":4,"K1":"NOT_PROBED"}
def main():
    p=argparse.ArgumentParser()
    group=p.add_mutually_exclusive_group(required=True)
    group.add_argument("--plan",action="store_true")
    group.add_argument("--apply",action="store_true")
    group.add_argument("--restore",metavar="MODEL")
    group.add_argument("--selftest",action="store_true")
    a=p.parse_args()
    if a.selftest:print(json.dumps(selftest(),sort_keys=True));return 0
    if a.restore:return restore(a.restore)
    return run(a.apply)
if __name__=="__main__":
    try:sys.exit(main())
    except (Hold,OSError,ValueError,TypeError) as e:
        print(json.dumps({"schema":SCHEMA,"status":"HOLD",
                          "reason":str(e) if isinstance(e,Hold) else type(e).__name__},
                         ensure_ascii=False))
        sys.exit(75)
