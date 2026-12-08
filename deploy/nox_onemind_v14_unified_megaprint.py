#!/usr/bin/env python3
"""NOX OneMind v14 unified MegaPrint, guarded native first-party execution.

One existing Supervisor, OwnerPort, queue, GPU owner, COMBANK and S03.
Never invent evidence: 32-cluster SuperCode graph is STAGED, not switched.
Invokes only the incumbent boot/AUTO15 executors under their own native gates.
No weight downloads, deletions, core replacement, new daemon or auto-training.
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
import struct
import subprocess
import sys
import tempfile
import time

ROOT=Path("/workspace/nox")
CHECKOUT=ROOT/"control_repo"
STATE=ROOT/"state"
REPORTS=ROOT/"control_reports"
STAGED=STATE/"nox_onemind_v14"
INTENT=STAGED/"attempt.json"
LOCK=STAGED/"once.lock"
GRAPH=STAGED/"onemind_graph.nxb"
OUT=REPORTS/"NOX_ONEMIND_V14_UNIFIED_MEGAPRINT.json"
SCHEMA="nox.onemind.megaprint.v14"
PINS={
 "deploy/nox_supercode_v12_contract.json":"d8c0dce6d8be7173b8767b00b2b96c66a392f725",
 "deploy/nox_supercode_binary_v12_13.py":"ea4ae51ffad1dbc445e390d9ca03a4eb6ee10fc4",
 "deploy/nox_supercode_only_v12_13.json":"79de5e8a3b913a45f9a970ea5e84cc4820b6eff5",
 "deploy/nox_k1_native_boot_v12.py":"57585ac6723bbf652f68a6769ebac64b697660ac",
 "deploy/nox_v136_auto15_native_24x7.py":"18511bb6d3b0f5837a9412da2782e043b9ea5a17",
 "deploy/nox_v137_global_readback.py":"b04d38d75ffd15a4e5ed09004abcc32b81210051",
}
STOP=("STOP","STOP_ALL","stop.active","stop_global","NOX_STOP","owner_stop.active")
CORE_NAMES=("CONSCIOUSNESS","PERSONA","ATLAS","VOICE",
            "REFLECTION","CORE","NEXUS","FORGE")
# Existing registered operations only; this list compiles links, not a second bus.
INTRA=((1,4101),(2,4101),(3,4103),(4,4116),
       (5,4101),(6,4097),(7,4121),(8,4128))
# source CL, destination CL, canonical opcode, review-needed flag
CROSS=(
 (13,2,4097,1),(2,10,4101,0),(10,18,4103,1),
 (3,17,4114,1),(17,4,4115,1),(4,22,4099,1),
 (22,25,4102,0),(27,28,4104,0),(28,17,4110,1),
 (25,18,4103,1),(18,29,4133,1),(29,30,4128,1),
 (30,20,4129,1),(20,32,4130,1),(32,12,4119,1),
 (12,1,4101,0),(23,22,4120,1),(24,1,4132,1),
 (14,15,4118,0),(16,25,4103,1),(31,20,4129,1)
)
GHEAD=struct.Struct("!4sHHI")
GEDGE=struct.Struct("!QQHH")
GRAPH_MAGIC=b"NXG1"
GRAPH_VERSION=1
class Hold(RuntimeError):pass

def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
def digest(data):
    return hashlib.sha256(data).hexdigest()
def regular(path,cap=3000000):
    if path.is_symlink() or not path.is_file():raise Hold("HOLD_NOT_REGULAR:"+path.name)
    fd=os.open(str(path),os.O_RDONLY|getattr(os,"O_NOFOLLOW",0))
    with os.fdopen(fd,"rb") as f:
        s=os.fstat(f.fileno())
        if not stat.S_ISREG(s.st_mode) or s.st_size>cap:raise Hold("HOLD_FILE_SIZE:"+path.name)
        raw=f.read(cap+1)
    if len(raw)>cap:raise Hold("HOLD_FILE_CAP:"+path.name)
    return raw
def run(argv,secs):
    try:
        p=subprocess.run(argv,stdin=subprocess.DEVNULL,capture_output=True,
                         text=True,timeout=secs,check=False)
        return p.returncode
    except (OSError,subprocess.TimeoutExpired):
        return 75
def git(args):
    p=subprocess.run(["git","-C",str(CHECKOUT),*args],capture_output=True,
                     text=True,stdin=subprocess.DEVNULL,timeout=14)
    if p.returncode:raise Hold("HOLD_GIT_SOURCE")
    return p.stdout.strip()
def native_source():
    if os.geteuid()!=0:raise Hold("HOLD_K1_ROOT")
    for p in (ROOT,CHECKOUT,STATE,REPORTS,CHECKOUT/".git"):
        if p.is_symlink() or not p.is_dir():raise Hold("HOLD_NATIVE_PATH:"+p.name)
    if git(["symbolic-ref","--quiet","--short","HEAD"])!="ops-activate":
        raise Hold("HOLD_BRANCH")
    for rel,sha in PINS.items():
        path=CHECKOUT/rel
        if not path.is_file() or path.is_symlink():raise Hold("HOLD_SOURCE_PATH:"+rel)
        if git(["rev-parse","HEAD:"+rel])!=sha:raise Hold("HOLD_PINNED_GIT:"+rel)
        if git(["hash-object","--no-filters",str(path)])!=sha:
            raise Hold("HOLD_PINNED_BYTES:"+rel)
    if git(["rev-parse","HEAD:"+str(Path("deploy")/Path(__file__).name)])!=git([
            "hash-object","--no-filters",str(Path(__file__))]):
        raise Hold("HOLD_SELF_SOURCE_DRIFT")
def fnv32_ascii(value):
    h=2166136261
    for b in value.encode("ascii"):
        h=((h^b)*16777619)&0xffffffff
    return h
def code64(ns_num,cid):
    return (ns_num<<32)|fnv32_ascii(cid)
def registry():
    x=json.loads(regular(CHECKOUT/"deploy/nox_supercode_v12_contract.json"))
    n=x["namespace_codes"];e=x["entries"];o=x["opcodes"]
    if x["schema"]!="nox.supercode.registry.v12.4" or len(n)!=74 or len(e)!=4524:
        raise Hold("HOLD_REGISTRY_SIZE")
    if len(o)!=38 or set(o.values())!=set(range(4097,4135)):
        raise Hold("HOLD_CANONICAL_OPCODES")
    ids=set();codes=set()
    for row in e:
        name=row["id"];ns=row["ns"]
        actual=code64(n[ns],name)
        if int(row["code64"],16)!=actual or name in ids or actual in codes:
            raise Hold("HOLD_CANONICAL_CODE64")
        ids.add(name);codes.add(actual)
    cmap={}
    for i in range(1,33):
        name=f"CL-{i:03d}"
        if name not in ids:raise Hold("HOLD_MISSING_CLUSTER")
        cmap[i]=code64(n["CL"],name)
    for i in range(1,9):
        if f"CO-{i:02d}" not in ids:raise Hold("HOLD_MISSING_CORE")
    return cmap,set(o.values())
def graph_bytes(cmap,ops):
    edges=[]
    for core,op in INTRA:
        first=(core-1)*4+1
        for i in range(first,first+3):edges.append((i,i+1,op,core==5))
    edges.extend(CROSS)
    if len(edges)!=45 or len(cmap)!=32:raise Hold("HOLD_GRAPH_COUNT")
    raw=bytearray(GHEAD.pack(GRAPH_MAGIC,GRAPH_VERSION,32,len(edges)))
    for src,dst,op,flag in edges:
        if src not in cmap or dst not in cmap or op not in ops or flag not in (0,1):
            raise Hold("HOLD_GRAPH_ABI")
        raw.extend(GEDGE.pack(cmap[src],cmap[dst],op,int(flag)))
    out=bytes(raw)+hashlib.sha256(raw).digest()
    if len(out)!=GHEAD.size+len(edges)*GEDGE.size+32:raise Hold("HOLD_GRAPH_SIZE")
    if digest(out[:-32])!=out[-32:].hex():raise Hold("HOLD_GRAPH_DIGEST")
    return out,edges
# C05 numeric gate: execution engine must request semantic evidence via
# existing trusted model adapter. This gate alone proves NO intelligence.
KEEP,RESEARCH,DEEPEN,REPLAN,BUILD,HOLD_STATE,REJECT=range(7)
def review_numeric(goal_ok,acceptance_ok,evidence_ok,gap_handler,
                   contradiction,forecast_error,alternate_gain,changed):
    if not goal_ok or not acceptance_ok:return HOLD_STATE
    if contradiction:return DEEPEN
    if not evidence_ok:return RESEARCH
    if gap_handler:return BUILD
    if changed and forecast_error>=0.35:return REPLAN
    if changed and alternate_gain>=0.15:return REPLAN
    return KEEP
def selftest():
    assert len(INTRA)==8 and len(CROSS)==21
    assert len(CORE_NAMES)==8
    test={i:i+0x100000000 for i in range(1,33)}
    packet,edges=graph_bytes(test,set(range(4097,4135)))
    assert len(packet)==GHEAD.size+45*GEDGE.size+32
    assert len(edges)==45
    assert fnv32_ascii("CL-001")==0xfe4c6b44
    assert review_numeric(0,1,1,0,0,0,0,1)==HOLD_STATE
    assert review_numeric(1,1,0,0,0,0,0,1)==RESEARCH
    assert review_numeric(1,1,1,1,0,0,0,1)==BUILD
    assert review_numeric(1,1,1,0,0,.4,0,1)==REPLAN
    assert review_numeric(1,1,1,0,0,.4,0,0)==KEEP
    assert review_numeric(1,1,1,0,1,0,0,1)==DEEPEN
    return {"schema":SCHEMA,"status":"SOURCE_SELFTEST_PASS",
            "clusters":32,"numeric_links":45,"C05_tests":6,
            "K1_native":"NOT_ATTESTED","COMBANK":"NOT_ATTESTED"}
def stop_active():
    return [n for n in STOP if any(os.path.lexists(str(p/n))
                                  for p in (ROOT,STATE))]
def boot_id():
    try:return regular(Path("/proc/sys/kernel/random/boot_id"),256).decode().strip()
    except (OSError,Hold,ValueError):return None
def supervisor():
    try:
        p=subprocess.run(["supervisorctl","status"],capture_output=True,
                         text=True,timeout=16,check=False)
        if p.returncode:return {"healthy":False,"workers":0,"services":0}
        lines=p.stdout.splitlines();real=[]
        for line in lines:
            m=re.search(r"nox_auto15_exec_(0[1-9]|1[0-5])\s+RUNNING\s+pid\s+(\d+)",line)
            if m:real.append((m.group(1),int(m.group(2))))
        return {"healthy":True,"services":len(lines),
                "workers":len(set(real)),
                "worker_slots":len(set(x[0] for x in real)),
                "worker_pids":len(set(x[1] for x in real))}
    except (OSError,subprocess.TimeoutExpired):
        return {"healthy":False,"workers":0,"services":0}
def native_readback():
    src=CHECKOUT/"deploy/nox_v137_global_readback.py"
    if not src.is_file():return 75
    return run([sys.executable,"-I","-B",str(src),"--once"],145)
def attested_readback(start_epoch):
    p=REPORTS/"NOX_V137_K1_GLOBAL_READBACK.json"
    try:
        if p.is_symlink() or p.stat().st_mtime<start_epoch-2:
            return False
        x=json.loads(regular(p))
        return x.get("status")=="FLEET_15_PHYSICAL_OBSERVED_NOT_PRODUCTION_ACCEPTED"
    except (OSError,ValueError,TypeError,Hold):
        return False
def summary():
    try:
        st=os.statvfs(str(ROOT))
        free=int(st.f_bavail*st.f_frsize)
    except OSError:free=0
    return {"boot_id":boot_id(),"stop_active":bool(stop_active()),
            "stop_count":len(stop_active()),"supervisor":supervisor(),
            "disk_free_bytes":free,"combank_accepted":"NOT_ATTESTED",
            "s03_replay":"NOT_ATTESTED","owner_lease":"NOT_ATTESTED"}
def atomic(path,data):
    if path.is_symlink() or path.parent.is_symlink() or not path.parent.is_dir():
        raise Hold("HOLD_WRITABLE_PATH")
    fd,temp=tempfile.mkstemp(prefix=".nox-onemind-",dir=str(path.parent))
    try:
        with os.fdopen(fd,"wb") as file:
            file.write(data);file.flush();os.fsync(file.fileno())
        os.chmod(temp,0o600);os.replace(temp,path)
        df=os.open(str(path.parent),os.O_RDONLY|getattr(os,"O_DIRECTORY",0))
        try:os.fsync(df)
        finally:os.close(df)
    finally:
        if os.path.exists(temp):os.unlink(temp)
def receipt(doc):
    payload=(json.dumps(doc,ensure_ascii=False,sort_keys=True,allow_nan=False)+"\n").encode()
    atomic(OUT,payload)
def stamp(doc):
    return (json.dumps(doc,ensure_ascii=False,sort_keys=True,allow_nan=False)+"\n").encode()
def ensure_stage():
    if STAGED.is_symlink():raise Hold("HOLD_STAGE_SYMLINK")
    if not STAGED.exists():STAGED.mkdir(mode=0o700)
    if not STAGED.is_dir():raise Hold("HOLD_STAGE_DIR")
def execute():
    native_source()
    ensure_stage()
    if LOCK.is_symlink():raise Hold("HOLD_LOCK_SYMLINK")
    with LOCK.open("a+") as lk:
        fcntl.flock(lk,fcntl.LOCK_EX|fcntl.LOCK_NB)
        existing=INTENT.exists() or INTENT.is_symlink()
        if existing:
            rc=native_readback()
            result={"schema":SCHEMA,"status":"HOLD_PRIOR_ATTEMPT_READBACK_ONLY",
                    "native_readback_rc":rc,"runtime":summary(),
                    "no_replay":True,"full_autonomy_attested":False}
            # Preserve the first effect report; reconciliation never overwrites it.
            return result
        r=summary()
        if r["stop_active"]:
            result={"schema":SCHEMA,"status":"HOLD_STOP_UNCHANGED","runtime":r,
                    "no_replay":True,"full_autonomy_attested":False}
            receipt(result);return result
        cmap,ops=registry()
        packet,edges=graph_bytes(cmap,ops)
        # One immutable attempt intent BEFORE touching existing native services.
        fd=os.open(str(INTENT),os.O_CREAT|os.O_EXCL|os.O_WRONLY|
                   getattr(os,"O_NOFOLLOW",0),0o600)
        with os.fdopen(fd,"wb") as f:
            f.write(stamp({"schema":SCHEMA,"at":utc(),"boot_id":r["boot_id"],
                           "stage":"STARTED","graph_sha256":digest(packet)}))
            f.flush();os.fsync(f.fileno())
        if GRAPH.is_symlink():raise Hold("HOLD_GRAPH_SYMLINK")
        if GRAPH.exists():
            if regular(GRAPH,150000)!=packet:raise Hold("HOLD_GRAPH_DRIFT")
        else:atomic(GRAPH,packet)
        result={"schema":SCHEMA,"started_at":utc(),"status":"K1_STAGE_ONLY",
                "graph_sha256":digest(packet),"graph_links":len(edges),
                "cluster_count":len(cmap),"canonical_ops":len(ops),
                "selfreview":selftest(),"runtime_before":r,
                "stages":[],"full_autonomy_attested":False}
        # Never change Supervisor on unknown provenance/STOP or an unsafe disk floor.
        if r["disk_free_bytes"]<5*2**30:
            result["status"]="HOLD_NATIVE_DISK_RESOURCE_FLOOR"
            result["runtime_after"]=summary();receipt(result);return result
        stages=(("existing_G0_G2","nox_k1_native_boot_v12.py","--once",225),
                ("existing_AUTO15","nox_v136_auto15_native_24x7.py","--install",355))
        for name,script,mode,limit in stages:
            if stop_active():
                result["stages"].append({"stage":name,"status":"HOLD_STOP"});break
            rc=run([sys.executable,"-I","-B",str(CHECKOUT/"deploy"/script),mode],limit)
            result["stages"].append({"stage":name,"rc":rc,
                                     "status":"EXECUTED_NOT_NATIVE_ACCEPTANCE" if rc==0 else "HOLD_STAGE"})
            if rc!=0:break
        native_readback_started=time.time()
        result["native_readback_rc"]=native_readback()
        result["runtime_after"]=summary()
        s=result["runtime_after"]["supervisor"]
        result["physical_15_observed_not_accepted"]=(result["native_readback_rc"]==0 and
            attested_readback(native_readback_started) and
            s.get("workers")==15 and s.get("worker_slots")==15 and
            s.get("worker_pids")==15)
        result["status"]=("PHYSICAL_15_OBSERVED_NOT_COMBANK_S03_ACCEPTED"
                         if result["physical_15_observed_not_accepted"]
                         else "HOLD_PARTIAL_OR_UNKNOWN_NATIVE_EFFECTS")
        result["completed_at"]=utc()
        receipt(result)
        return result
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("mode",choices=("selftest","audit","run"))
    args=parser.parse_args()
    if args.mode=="selftest":
        print(json.dumps(selftest(),sort_keys=True));return 0
    if args.mode=="audit":
        data={"schema":SCHEMA,"status":"READ_ONLY_NATIVE_STATUS",
              "runtime":summary(),"full_autonomy_attested":False}
        print(json.dumps(data,sort_keys=True));return 0
    try:
        data=execute()
        print(json.dumps({"schema":SCHEMA,"status":data["status"],
                          "report":str(OUT),"full_autonomy_attested":False},
                         sort_keys=True))
        return 0 if data["status"]=="PHYSICAL_15_OBSERVED_NOT_COMBANK_S03_ACCEPTED" else 75
    except (Hold,OSError,ValueError,TypeError,KeyError,subprocess.TimeoutExpired) as e:
        print(json.dumps({"schema":SCHEMA,"status":"HOLD_SAFE",
                          "reason":str(e)[:160] if isinstance(e,Hold)
                          else type(e).__name__},sort_keys=True));return 75
if __name__=="__main__":
    raise SystemExit(main())
