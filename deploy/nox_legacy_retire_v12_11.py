#!/usr/bin/env python3
"""NOX K1 v12.11 narrow irreversible legacy cleanup.
Operator has waived backup. Discovery is automatic but deletion is LIMITED to
obsolete DeepSeek-V4.1-Flash, gpt-oss-120b, abandoned _to_delete and stale
partial model downloads. S03, map-listed weights, runtime, queues and code
are never candidates. A protected/unknown/live path => HOLD, not guessed PASS.
"""
from __future__ import annotations
import argparse, datetime as dt, errno, fcntl, hashlib, json, os, re
from pathlib import Path
import stat, sys, tempfile, time

ROOT=Path("/workspace/nox")
MODEL=ROOT/"models"
DEPLOY=ROOT/"control_repo/deploy"
STATE=ROOT/"state"
REPORTS=ROOT/"control_reports"
OUT=REPORTS/"NOX_LEGACY_RETIRE_V12_11.json"
STOP=("STOP","STOP_ALL","stop.active","stop_global","NOX_STOP","owner_stop.active")
OLD=re.compile(r"(?:deepseek[-_. ]*v4[-_. ]*1[-_. ]*flash|gpt[-_. ]*oss[-_. ]*120b)",re.I)
PART=(".part",".incomplete")
GIB=1024**3
class Hold(Exception): pass
def now():return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
def gate(root):
    st=root/"state"
    if not st.is_dir() or st.is_symlink():raise Hold("HOLD_STATE_UNKNOWN")
    if any((st/x).exists() for x in STOP):raise Hold("HOLD_STOP_ACTIVE")
def load(path):
    if path.is_symlink() or path.stat().st_size>4_000_000:raise Hold("HOLD_SOURCE_PATH")
    with path.open("rb") as f:return json.load(f)
def canonical(root):
    rows=load(root/"control_repo/deploy/model_map.json")
    r=load(root/"control_repo/deploy/nox_model_printpatch_manifest_v12_6.json")
    if not isinstance(rows,list) or len(rows)!=91 or len({x["name"] for x in rows})!=91:
        raise Hold("HOLD_91_CATALOG_DRIFT")
    if not isinstance(r,dict) or not any(x.get("id")=="DEL-010" for x in r.get("retirement_plan",[])):
        raise Hold("HOLD_RETIREMENT_CONTRACT")
    protected=set()
    for x in rows:
        rel=x["path"]
        if not isinstance(rel,str) or not rel.startswith("models/") or ".." in Path(rel).parts:
            raise Hold("HOLD_MODEL_PATH")
        protected.add((root/rel).absolute())
    # The existing candidate may not appear in model_map, but it is not legacy.
    protected.add(root/"models/candidates/lfm3-1.7b-qad-q4")
    return protected
def protected(path,paths):
    for p in paths:
        if path==p or path in p.parents or p in path.parents:return True
    return False
def name_is_legacy(path):
    return bool(OLD.search(path.name))
def discover(root,paths,days=2):
    home=root/"models"
    if not home.is_dir() or home.is_symlink():raise Hold("HOLD_MODEL_ROOT_UNKNOWN")
    candidates={}
    cutoff=time.time()-days*86400
    for base,dirs,files in os.walk(home,topdown=True,followlinks=False):
        folder=Path(base)
        dirs[:]=[d for d in dirs if not (folder/d).is_symlink()]
        if folder.is_symlink():continue
        # Quarantined artifacts explicitly abandoned by legacy tooling.
        if folder==home/"_to_delete":
            for d in list(dirs):
                p=folder/d
                if not protected(p,paths):
                    candidates[str(p)]=("ABANDONED_QUARANTINE_DIR",True)
            dirs[:]=[]
            for f in files:
                p=folder/f
                if not p.is_symlink() and not protected(p,paths):
                    candidates[str(p)]=("ABANDONED_QUARANTINE_FILE",False)
            continue
        for d in list(dirs):
            p=folder/d
            if name_is_legacy(p) and not protected(p,paths):
                candidates[str(p)]=("EXCLUDED_LEGACY_MODEL_DIR",True)
                dirs.remove(d)
        if protected(folder,paths) and folder in paths:
            # Partial files still allowed by age rule only if fully stopped downloads.
            pass
        for f in files:
            p=folder/f
            if p.is_symlink() or protected(p,paths):continue
            if name_is_legacy(p):
                candidates[str(p)]=("EXCLUDED_LEGACY_WEIGHT",False)
            elif f.endswith(PART) and p.stat().st_mtime<cutoff:
                candidates[str(p)]=("STALE_PARTIAL_48H",False)
    return [(Path(k),v[0],v[1]) for k,v in sorted(candidates.items())]
def process_census(root,candidates):
    """Fail closed for unknown process visibility; never trust a name-only check."""
    proc=Path("/proc")
    if not proc.is_dir():raise Hold("HOLD_PROC_UNAVAILABLE")
    active=[]
    need=[str(p) for p,_,_ in candidates]
    for pid in proc.iterdir():
        if not pid.name.isdigit():continue
        try:
            cmd=(pid/"cmdline").read_bytes()[:64_000].decode("utf-8","replace")
            maps=(pid/"maps").read_bytes()[:8_000_000].decode("utf-8","replace")
            found=[p for p in need if p in cmd or p in maps]
            # Existing loader may hold a partially downloaded file under another name.
            if re.search(r"(?:load_all_models|download_all|aria2c|hf[-_]download)",cmd,re.I):
                active.append("ACTIVE_DOWNLOAD_PROCESS")
            active.extend(found)
            fd=pid/"fd"
            for item in fd.iterdir():
                try: dest=os.readlink(item)
                except OSError as e:
                    if e.errno in (errno.ENOENT,errno.ESRCH):continue
                    raise
                active.extend(p for p in need if dest.startswith(p+"/") or dest==p)
        except OSError as e:
            if e.errno in (errno.ENOENT,errno.ESRCH):continue
            raise Hold("HOLD_PROC_VISIBILITY")
    # Supervisor source references are not necessarily live but must block deletion.
    conf=Path("/etc/supervisor/conf.d")
    if not conf.is_dir():raise Hold("HOLD_SUPERVISOR_CONFIG_UNAVAILABLE")
    for p in conf.glob("*.conf"):
        if p.is_symlink():raise Hold("HOLD_SUPERVISOR_SYMLINK")
        raw=p.read_bytes()
        if len(raw)>100_000:raise Hold("HOLD_SUPERVISOR_CONFIG_TOO_LARGE")
        txt=raw.decode("utf-8","replace")
        active.extend(item for item in need if item in txt)
    return sorted(set(active))
def delete_fd_tree(parentfd,name,device,limits):
    st=os.stat(name,dir_fd=parentfd,follow_symlinks=False)
    if stat.S_ISLNK(st.st_mode) or st.st_dev!=device:raise Hold("HOLD_MOUNT_OR_SYMLINK")
    if stat.S_ISREG(st.st_mode):
        limits["files"]+=1;limits["bytes"]+=st.st_size
        if limits["files"]>60_000 or limits["bytes"]>800*GIB:raise Hold("HOLD_CLEANUP_BATCH_LIMIT")
        os.unlink(name,dir_fd=parentfd);return
    if not stat.S_ISDIR(st.st_mode):raise Hold("HOLD_UNKNOWN_NODE_TYPE")
    flags=os.O_RDONLY|os.O_DIRECTORY|getattr(os,"O_NOFOLLOW",0)
    child=os.open(name,flags,dir_fd=parentfd)
    try:
        # Enumerate before unlinking, including symlinks and mount points.
        entries=list(os.scandir(child))
        for ent in entries:
            s=os.stat(ent.name,dir_fd=child,follow_symlinks=False)
            if stat.S_ISLNK(s.st_mode) or s.st_dev!=device:
                raise Hold("HOLD_UNTRUSTED_TREE")
        for ent in entries:delete_fd_tree(child,ent.name,device,limits)
        os.fsync(child)
    finally:os.close(child)
    os.rmdir(name,dir_fd=parentfd)
def erase(root,path,limits):
    rootfd=os.open(str(root/"models"),os.O_RDONLY|os.O_DIRECTORY|getattr(os,"O_NOFOLLOW",0))
    fd=rootfd
    try:
        rel=path.relative_to(root/"models")
        if not rel.parts or ".." in rel.parts:raise Hold("HOLD_DELETE_BOUNDARY")
        device=os.fstat(rootfd).st_dev
        for part in rel.parts[:-1]:
            nxt=os.open(part,os.O_RDONLY|os.O_DIRECTORY|getattr(os,"O_NOFOLLOW",0),dir_fd=fd)
            if os.fstat(nxt).st_dev!=device:raise Hold("HOLD_CROSS_FILESYSTEM")
            if fd!=rootfd:os.close(fd)
            fd=nxt
        delete_fd_tree(fd,rel.parts[-1],device,limits)
        os.fsync(fd)
    finally:
        if fd!=rootfd:os.close(fd)
        os.close(rootfd)
def save(root,obj):
    parent=root/"control_reports"
    if parent.is_symlink() or not parent.is_dir():raise Hold("HOLD_REPORT_DIRECTORY")
    path=parent/"NOX_LEGACY_RETIRE_V12_11.json"
    if path.is_symlink():raise Hold("HOLD_REPORT_SYMLINK")
    fd,temp=tempfile.mkstemp(prefix=".nox-retire-",dir=str(parent))
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(obj,f,ensure_ascii=False,sort_keys=True,allow_nan=False)
            f.write("\n");f.flush();os.fsync(f.fileno())
        os.chmod(temp,0o600);os.replace(temp,path)
    finally:
        if os.path.exists(temp):os.unlink(temp)
def execute(root,apply=False):
    gate(root)
    if root==ROOT and (root/"control_repo/.git").is_dir() is False:raise Hold("HOLD_K1_CHECKOUT")
    paths=canonical(root)
    candidates=discover(root,paths)
    result={"schema":"nox.legacy.retire.v12.11","at":now(),
            "status":"PLAN_ONLY" if not apply else "HOLD",
            "model_map_count":91,"backup_created":False,
            "s03_modified":False,"active_weights_deleted":False,
            "candidate_count":len(candidates),"deleted_count":0,"deleted_bytes":0,
            "items":[{"kind":why,"path":str(p.relative_to(root)), "state":"PLANNED"} for p,why,_ in candidates]}
    if not apply:return result
    # No deletion if model users or ongoing downloads are not conclusively absent.
    busy=process_census(root,candidates)
    if busy:
        result["status"]="HOLD_CANDIDATE_OR_DOWNLOADER_BUSY"
        result["busy_count"]=len(busy)
        return result
    for i,(p,why,_) in enumerate(candidates):
        gate(root)
        # no late cross-component path drift
        if protected(p,paths):raise Hold("HOLD_PROTECTED_MODEL")
        info={"files":0,"bytes":0}
        erase(root,p,info)
        result["deleted_count"]+=1;result["deleted_bytes"]+=info["bytes"]
        result["items"][i]["state"]="DELETED"
    result["status"]="DELETED_VERIFIED_SCOPE" if candidates else "NOTHING_TO_RETIRE"
    return result
def selftest():
    with tempfile.TemporaryDirectory() as d:
        r=Path(d);(r/"state").mkdir();(r/"models/_to_delete").mkdir(parents=True)
        legacy=r/"models/deepseek-v4.1-flash-OLD"
        legacy.mkdir();(legacy/"shard.gguf").write_bytes(b"old")
        (r/"models/_to_delete/trash").mkdir()
        (r/"models/_to_delete/trash/obsolete.part").write_bytes(b"old")
        keep=r/"models/warm/gpt-oss-20b";keep.mkdir(parents=True)
        (keep/"live.gguf").write_bytes(b"live")
        paths={keep}
        x=discover(r,paths)
        assert any(p==legacy for p,_,_ in x)
        assert not any(keep in p.parents or p==keep for p,_,_ in x)
        limits={"files":0,"bytes":0};erase(r,legacy,limits)
        assert not legacy.exists() and limits["bytes"]==3
        assert (keep/"live.gguf").read_bytes()==b"live"
        (r/"state/STOP").touch()
        try:gate(r)
        except Hold: pass
        else:raise AssertionError("STOP bypass")
    return {"selftest":"PASS_CLEAN_SCOPE_AND_STOP_LOCAL_ONLY","K1":"NOT_PROBED"}
def main():
    parser=argparse.ArgumentParser()
    modes=parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--selftest",action="store_true")
    modes.add_argument("--plan",action="store_true")
    modes.add_argument("--apply",action="store_true")
    args=parser.parse_args()
    try:
        if args.selftest:r=selftest()
        else:
            r=execute(ROOT,apply=args.apply)
            if args.apply:save(ROOT,r)
        print(json.dumps(r,ensure_ascii=False,sort_keys=True),flush=True)
        return 0 if not (r.get("status","").startswith("HOLD")) else 75
    except (OSError,ValueError,TypeError,KeyError,Hold) as e:
        msg=str(e) if isinstance(e,Hold) else type(e).__name__
        r={"schema":"nox.legacy.retire.v12.11","status":"HOLD","reason":msg,
           "deleted_count":"UNKNOWN_PARTIAL_IF_IO_ERROR","backup_created":False}
        try:
            if args.apply:save(ROOT,r)
        except Exception:pass
        print(json.dumps(r,ensure_ascii=False),flush=True)
        return 75
if __name__=="__main__":sys.exit(main())
