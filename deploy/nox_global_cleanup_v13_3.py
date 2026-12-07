#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""NOX v13.3 | global hygiene: one native coordinator, no shadow cleaner.

FULL INVENTORY: models, source, services, S03, queue, training, release,
downloads, reports, cache, configuration.  Apply is intentionally narrow:
old reproducible bytecode + exact duplicate unmapped weights via the EXISTING
pinned DL100 cleaner. Excluded legacy weights belong to v12.12 RETIRE.
All other deletions require a separately evidenced native owner decision.
No backup created, no service/host restart, no deletion of active state.
"""
import argparse, datetime, fcntl, hashlib, json, os, re, stat
import subprocess, sys, tempfile, time
from pathlib import Path

ROOT=Path("/workspace/nox")
SCHEMA="nox.v13.3.global-clean"
REL="NOX-V12.12-K1-20261207-R1"
SCRIPT="deploy/nox_global_cleanup_v13_3.py"
EXACT="deploy/nox_dl100_exact_clean.py"
BLOBS={EXACT:"44dd46da17a1d1c35f4a27f04a9b978332d4bcb1",
       "deploy/model_map.json":"f45b6bed31d3008762f4539ae68acc06b62f465f"}
STOP=("STOP","STOP_ALL","stop.active","stop_global","NOX_STOP","owner_stop.active")
PROTECTED={"state","s03","memory","memories","queue","queues","tasks","models",
           "weights","adapters","checkpoints","datasets","training","logs",
           "control_reports","releases","backups",".git"}
CATS=("models","source","services","memory_s03","queue","training",
      "releases_artifacts","downloads","logs_receipts","cache","configs","other")
class Hold(Exception): pass
def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def digest(data): return hashlib.sha256(data).hexdigest()
def load(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size>4_000_000:
        raise Hold("HOLD_RECEIPT_INVALID:"+path.name)
    return json.loads(path.read_bytes())
def stop(root):
    if not (root/"state").is_dir() or (root/"state").is_symlink():
        raise Hold("HOLD_NO_NATIVE_STATE")
    if any((root/"state"/x).exists() for x in STOP):
        raise Hold("HOLD_STOP_ACTIVE")
def pinned(root,rel,expected=None):
    repo=root/"control_repo"
    file=repo/rel
    if file.is_symlink() or not file.is_file():
        raise Hold("HOLD_SOURCE_MISSING:"+rel)
    def git(args):
        try:
            p=subprocess.run(["git","-C",str(repo)]+args,stdin=subprocess.DEVNULL,
                  capture_output=True,text=True,timeout=12,check=False)
        except (OSError,subprocess.TimeoutExpired): raise Hold("HOLD_GIT_UNAVAILABLE")
        if p.returncode: raise Hold("HOLD_UNTRACKED:"+rel)
        return p.stdout.strip()
    base=git(["rev-parse","--verify","HEAD:"+rel])
    disk=git(["hash-object","--no-filters",str(file)])
    if not re.fullmatch("[0-9a-f]{40}",base) or disk!=base:
        raise Hold("HOLD_DIRTY_SOURCE:"+rel)
    if expected and base!=expected:
        raise Hold("HOLD_PIN_MISMATCH:"+rel)
    return base
def native_gate(root):
    if root!=ROOT or root.is_symlink() or root.resolve(strict=True)!=ROOT:
        raise Hold("HOLD_K1_NATIVE_ROOT")
    if os.geteuid()!=0: raise Hold("HOLD_ROOT_REQUIRED_FOR_PROC")
    stop(root)
    if not (root/"control_reports").is_dir():
        raise Hold("HOLD_NO_NATIVE_REPORTS")
    pins={x:pinned(root,x,exp) for x,exp in [(SCRIPT,None),*BLOBS.items()]}
    owner=root/"state/nox_owner_auto15_binding.json"
    if owner.is_symlink() or not owner.is_file():
        raise Hold("HOLD_NATIVE_OWNER_UNBOUND")
    binding=digest(owner.read_bytes())
    pre=load(root/"control_reports/NOX_V1212_PREPARE.json")
    fin=load(root/"control_reports/NOX_V1212_FINAL.json")
    if (pre.get("schema")!="nox.native.release.stage.v12.12" or
        fin.get("schema")!="nox.native.release.stage.v12.12" or
        pre.get("release_id")!=REL or fin.get("release_id")!=REL or
        pre.get("stage")!="prepare" or fin.get("stage")!="final" or
        pre.get("status")!="PREPARED" or
        fin.get("status")!="CORE_RESTARTED_AND_CHAT_INFERRED_NOT_FULL_AUTONOMY" or
        pre.get("attempt")!=fin.get("attempt") or
        pre.get("source_sha256")!=fin.get("source_sha256") or
        pre.get("owner_binding_sha256")!=binding or
        fin.get("owner_binding_sha256")!=binding):
        raise Hold("HOLD_FINAL_CHAIN_UNKNOWN")
    t=fin.get("updated_epoch")
    if not isinstance(t,(int,float)) or not 0<=time.time()-t<3*3600:
        raise Hold("HOLD_FINAL_RECEIPT_STALE")
    return {"attempt":fin["attempt"],"owner_binding_sha256":binding,"git_blobs":pins}
def occupied():
    if os.geteuid()!=0: raise Hold("HOLD_PROC_PERMISSION")
    busy=set()
    for pid in os.listdir("/proc"):
        if not pid.isdigit(): continue
        p=Path("/proc")/pid
        try:
            for fd in (p/"fd").iterdir():
                try:
                    path=os.readlink(fd)
                    if path.startswith("/"):
                        busy.add(Path(path.removesuffix(" (deleted)")).resolve(strict=False))
                except FileNotFoundError: pass
            for line in (p/"maps").read_text(errors="replace").splitlines():
                if "/" in line:
                    path=line[line.find("/"):].strip().removesuffix(" (deleted)")
                    if path.startswith("/"): busy.add(Path(path).resolve(strict=False))
        except FileNotFoundError: continue
        except (OSError,PermissionError): raise Hold("HOLD_INCOMPLETE_PROC")
    return busy
def kind(rel):
    seg=set(p.lower() for p in rel.parts)
    if seg & {"models","weights"}: return "models"
    if seg & {"s03","memory","memories"}: return "memory_s03"
    if seg & {"queue","queues","tasks","selfwork"}: return "queue"
    if seg & {"train","training","checkpoints","adapters","datasets"}: return "training"
    if seg & {"cache",".cache","__pycache__","tmp","temp"}: return "cache"
    if seg & {"download","downloads"}: return "downloads"
    if seg & {"releases","artifacts","dist","build","exports","_to_delete","backups"}: return "releases_artifacts"
    if seg & {"logs","control_reports"}: return "logs_receipts"
    if seg & {"serve","supervisor","services"}: return "services"
    if seg & {"config","conf",".ssh","secrets"}: return "configs"
    if seg & {"control_repo","deploy","src","frontend","web"}: return "source"
    return "other"
def census(root):
    if root.is_symlink() or not root.is_dir(): raise Hold("HOLD_ROOT")
    dev=root.stat().st_dev
    result={k:{"files":0,"bytes":0} for k in CATS}
    count=0
    for dirname,dirs,files in os.walk(root,followlinks=False):
        folder=Path(dirname)
        if folder.stat().st_dev!=dev:
            dirs[:]=[]
            continue
        dirs[:]=[d for d in dirs if not (folder/d).is_symlink()]
        for name in files:
            count+=1
            if count>240000: raise Hold("HOLD_INVENTORY_TOO_LARGE")
            p=folder/name
            try: s=p.lstat()
            except OSError: raise Hold("HOLD_INVENTORY_DRIFT")
            if stat.S_ISREG(s.st_mode):
                bucket=result[kind(p.relative_to(root))]
                bucket["files"]+=1
                bucket["bytes"]+=s.st_size
    return {"files_seen":count,"scopes":result,"complete_within_root":True}
def bytecode_candidates(root):
    repo=root/"control_repo"
    out=[]
    if not repo.is_dir() or repo.is_symlink(): return out
    dev=root.stat().st_dev
    for dirname,dirs,files in os.walk(repo,followlinks=False):
        folder=Path(dirname)
        rel=folder.relative_to(repo)
        if any(s in PROTECTED for s in rel.parts):
            dirs[:]=[]
            continue
        dirs[:]=[d for d in dirs if d not in PROTECTED and not (folder/d).is_symlink()]
        if folder.name!="__pycache__": continue
        for name in files:
            if not name.endswith(".pyc"): continue
            p=folder/name
            src=folder.parent/(name.split(".")[0]+".py")
            if p.is_symlink() or src.is_symlink() or not src.is_file(): continue
            st=p.lstat()
            if (not stat.S_ISREG(st.st_mode) or st.st_dev!=dev or
                st.st_nlink!=1 or st.st_size>8_000_000 or
                time.time()-st.st_mtime<48*3600): continue
            out.append({"path":str(p.relative_to(root)),"src":str(src.relative_to(root)),
                        "bytes":st.st_size,"mtime_ns":st.st_mtime_ns,
                        "sha256":digest(p.read_bytes())})
            if len(out)>20000: raise Hold("HOLD_TOO_MANY_PYC")
    return out
def prune_bytecode(root,rows):
    if sum(x["bytes"] for x in rows)>2*1024**3:
        raise Hold("HOLD_PYC_BUDGET")
    paths=occupied()
    deleted=[]
    for row in rows:
        stop(root)
        p=root/row["path"]
        src=root/row["src"]
        if p.is_symlink() or src.is_symlink() or not src.is_file():
            raise Hold("HOLD_BYTECODE_SOURCE_DRIFT")
        st=p.lstat()
        if (st.st_nlink!=1 or st.st_size!=row["bytes"] or
            st.st_mtime_ns!=row["mtime_ns"] or
            p.resolve(strict=False) in paths or digest(p.read_bytes())!=row["sha256"]):
            raise Hold("HOLD_BYTECODE_CHANGED")
        p.unlink()
        deleted.append(row["path"])
    return {"files":len(deleted),"bytes":sum(x["bytes"] for x in rows),
            "paths":deleted[:100]}
def exact_weights(root):
    pinned(root,EXACT,BLOBS[EXACT])
    try:
        p=subprocess.run([sys.executable,"-I","-B",str(root/"control_repo"/EXACT),
                          "--root",str(root),"--apply"],stdin=subprocess.DEVNULL,
                          capture_output=True,text=True,timeout=780,check=False)
        result=json.loads(p.stdout[-300000:])
    except (OSError,ValueError,subprocess.TimeoutExpired):
        raise Hold("HOLD_EXACT_DUPLICATE_EXECUTOR")
    if (p.returncode!=0 or result.get("schema")!="nox.k1.dl100.cleanup.v1" or
        result.get("unique_weight_deleted") is not False or
        result.get("model_map_changed") is not False):
        raise Hold("HOLD_EXACT_DUPLICATE_RECEIPT")
    return {"deleted_count":result.get("deleted_count",0),
            "deleted_bytes":result.get("deleted_bytes",0),
            "candidates":result.get("candidates_count",0)}
def write(root,report):
    folder=root/"control_reports"
    if not folder.is_dir() or folder.is_symlink(): return
    target=folder/"NOX_V13_3_GLOBAL_CLEAN.json"
    if target.is_symlink(): raise Hold("HOLD_REPORT_SYMLINK")
    fd,temp=tempfile.mkstemp(prefix=".noxv133-",dir=str(folder))
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(report,f,ensure_ascii=False,sort_keys=True,allow_nan=False)
            f.write("\n");f.flush();os.fsync(f.fileno())
        os.chmod(temp,0o600);os.replace(temp,target)
    finally:
        if os.path.exists(temp): os.unlink(temp)
def main():
    parser=argparse.ArgumentParser()
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--plan",action="store_true")
    mode.add_argument("--apply",action="store_true")
    parser.add_argument("--root",default=str(ROOT))
    a=parser.parse_args()
    root=Path(a.root).resolve(strict=True)
    if a.apply and (Path(a.root)!=ROOT or root!=ROOT):
        raise Hold("HOLD_APPLY_REQUIRES_K1")
    report={"schema":SCHEMA,"mode":"APPLY" if a.apply else "PLAN",
            "observed_at":now(),"status":"PLANNED_NOT_EXECUTED",
            "host_rebooted":False,"services_restarted":False,
            "s03_modified":False,"queue_modified":False,
            "unique_weight_removed":False,"backup_created":False,
            "disabled_legacy_cleaner":"deploy/mega/cleanup.py",
            "excluded_weight_cleanup":"OWNED_BY_EXISTING_V12.12_RETIRE",
            "hold_scopes":["active models","source files","S03","queue","training",
             "receipts","services","unique weights","artifacts with unknown consumers"]}
    if a.apply:
        stop(root)
        lockpath=root/"state/nox_global_cleanup_v13_3.lock"
        if lockpath.is_symlink(): raise Hold("HOLD_CLEANUP_LOCK_SYMLINK")
        with lockpath.open("a+") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            report["native_gate"]=native_gate(root)
            prior_path=root/"control_reports/NOX_V13_3_GLOBAL_CLEAN.json"
            if prior_path.is_symlink() or not prior_path.is_file():
                raise Hold("HOLD_FULL_PLAN_MISSING")
            prior=load(prior_path)
            if (prior.get("schema")!=SCHEMA or prior.get("mode")!="PLAN" or
                prior.get("status")!="PLANNED_NOT_EXECUTED" or
                not prior.get("inventory",{}).get("complete_within_root") or
                not 0<=time.time()-prior_path.stat().st_mtime<3*3600):
                raise Hold("HOLD_FRESH_FULL_PLAN_REQUIRED")
            report["inventory"]=prior["inventory"]
            report["prior_plan_sha256"]=digest(prior_path.read_bytes())
            rows=bytecode_candidates(root)
            report["bytecode_candidates"]=len(rows)
            report["duplicate_weights"]=exact_weights(root)
            report["bytecode_removed"]=prune_bytecode(root,rows)
            report["deleted_files"]=report["duplicate_weights"]["deleted_count"]+report["bytecode_removed"]["files"]
            report["deleted_bytes"]=report["duplicate_weights"]["deleted_bytes"]+report["bytecode_removed"]["bytes"]
            report["status"]="SCOPED_CLEAN_EXECUTED_OTHER_SCOPES_HELD"
            write(root,report)
    else:
        report["inventory"]=census(root)
        report["bytecode_candidates"]=len(bytecode_candidates(root))
        report["deleted_files"]=0
        report["deleted_bytes"]=0
        write(root,report)
    print(json.dumps({k:report.get(k) for k in
            ("schema","status","mode","deleted_files","deleted_bytes",
             "bytecode_candidates","hold_scopes")},ensure_ascii=False))
if __name__=="__main__":
    try: main()
    except (Hold,OSError,ValueError,BlockingIOError) as e:
        print(json.dumps({"schema":SCHEMA,"status":"HOLD","reason":str(e)[:160],
                          "deleted_files":"UNKNOWN_IF_PARTIAL"},ensure_ascii=False))
        raise SystemExit(75)
