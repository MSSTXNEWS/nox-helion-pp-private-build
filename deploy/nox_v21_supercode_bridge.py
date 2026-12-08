#!/usr/bin/env python3
"""NOX HELION v21: 4,524 Code64 x 10 numeric C01-C08 bridges + 24/7 C08 staging.

Source-only evolutionary capability. NEVER installs patches in the live owner,
alters the original 52-byte ABI, creates synthetic TaskIDs, or claims subjective
consciousness. NATIVE completion requires original OwnerPort/STOP/CAS, JUDGE,
COMBANK and S03 receipts. Existing G2/C05 services remain authoritative.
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
import signal
import stat
import struct
import subprocess
import sys
import tempfile
import time

SCHEMA="nox.supercode.evolution.v21"
ROOT=Path("/workspace/nox")
REPO=ROOT/"control_repo"
STATE=ROOT/"state"
REPORTS=ROOT/"control_reports"
WORK=STATE/"nox_v21_evolution"
OVERLAY=WORK/"bridges_4524_x10.bin"
REPORT=REPORTS/"NOX_V21_EVOLUTION_NATIVE.json"
REPAIR=WORK/"fairness_source_candidate"
LOCK=WORK/"v21.lock"
MONITOR_LOCK=WORK/"v21_serve.lock"
SELF="deploy/nox_v21_supercode_bridge.py"
REG="deploy/nox_supercode_v12_contract.json"
SPEC="deploy/nox_v21_evolution_bridges.json"
FLEET="deploy/nox_auto15_native_megafleet_v12_8.py"
FLEET_TEST="deploy/test_nox_auto15_dynamic_lease_capacity.py"
V20="deploy/nox_v20_onecanon.py"
PINS={
    REG:"d8c0dce6d8be7173b8767b00b2b96c66a392f725",
    SPEC:"244194316cb098bcaae184327e292dcb1195fa40",
    FLEET:"313f798177fdb3c98781ccf0f1487635f52f4282",
    FLEET_TEST:"f2e1877f31992bc4397eef2d3147b9a71a38cc1d",
    V20:"571f887fefa081ec12ff32aacd6898dfdea9403a",
}
MAGIC=b"NOX21B10"
HEADER_FMT=">8sHIH32s32s"
REC_FMT=">Q"+("QH"*10)
STOP=("STOP","STOP_ALL","stop.active","stop_global",
      "NOX_STOP","owner_stop.active")
SERVICE="nox_onecanon_c08_proposer_v21"
OLD_GATE=b"if int(role)>capacity or len(leases)>=capacity:"
NEW_GATE=b"if len(leases)>=capacity:"
class Hold(RuntimeError):pass

def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
def digest(b):
    return hashlib.sha256(b).hexdigest()
def encode(j):
    return (json.dumps(j,sort_keys=True,ensure_ascii=True,
                       allow_nan=False,separators=(",",":"))+"\n").encode()
def regular(path,maximum=3_000_000):
    if path.is_symlink() or not path.is_file():
        raise Hold("HOLD_NOT_REGULAR:"+path.name)
    fd=os.open(str(path),os.O_RDONLY|getattr(os,"O_NOFOLLOW",0))
    with os.fdopen(fd,"rb") as f:
        info=os.fstat(f.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size>maximum:
            raise Hold("HOLD_FILE_SIZE_OR_TYPE:"+path.name)
        data=f.read(maximum+1)
    if len(data)>maximum:raise Hold("HOLD_FILE_CAP")
    return data
def native_root():
    if os.geteuid()!=0:raise Hold("HOLD_K1_ROOT")
    for d in (ROOT,REPO,REPO/".git",STATE,REPORTS):
        if not d.is_dir() or d.is_symlink():
            raise Hold("HOLD_K1_DIRECTORY:"+d.name)
def git(*args):
    try:
        p=subprocess.run(["git","-C",str(REPO),*args],capture_output=True,
             text=True,check=False,timeout=18,stdin=subprocess.DEVNULL,
             env=dict(os.environ,GIT_TERMINAL_PROMPT="0"))
    except (OSError,subprocess.TimeoutExpired):
        raise Hold("HOLD_GIT_EXEC") from None
    if p.returncode:raise Hold("HOLD_GIT_NONZERO")
    return p.stdout.strip()
def native_source_gate():
    native_root()
    if git("symbolic-ref","--quiet","--short","HEAD")!="ops-activate":
        raise Hold("HOLD_CONTROL_BRANCH")
    for rel,expected in PINS.items():
        p=REPO/rel
        if p.is_symlink() or not p.is_file():
            raise Hold("HOLD_SOURCE_MISSING:"+Path(rel).name)
        if git("rev-parse","HEAD:"+rel)!=expected or \
           git("hash-object","--no-filters",str(p))!=expected:
            raise Hold("HOLD_SOURCE_PIN_DRIFT:"+Path(rel).name)
    p=REPO/SELF
    if not p.is_file() or p.is_symlink() or \
       git("rev-parse","HEAD:"+SELF)!=git("hash-object","--no-filters",str(p)):
        raise Hold("HOLD_SELF_SOURCE_DRIFT")
def stopped():
    return [s for base in (ROOT,STATE) for s in STOP
            if os.path.lexists(str(base/s))]
def reserve():
    st=os.statvfs(str(ROOT))
    free=st.f_bavail*st.f_frsize/2**30
    mem=[]
    try:
        lim=Path("/sys/fs/cgroup/memory.max").read_text().strip()
        use=int(Path("/sys/fs/cgroup/memory.current").read_text())
        if lim.isdigit():mem.append(max(0,(int(lim)-use)/2**30))
    except (OSError,ValueError):pass
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                mem.append(int(line.split()[1])/2**20);break
    except (OSError,ValueError,IndexError):pass
    ram=min(mem) if mem else None
    return {"disk_free_gib":round(free,2),
            "ram_available_gib":round(ram,2) if ram is not None else None,
            "can_stage":free>=5 and ram is not None and ram>=1.5}
def atomic(path,data,overwrite=False):
    if path.is_symlink() or path.parent.is_symlink() or not path.parent.is_dir():
        raise Hold("HOLD_BAD_WRITE_PATH")
    if path.exists():
        if regular(path,max(len(data)+1000,1_000_000))==data:
            return "IDENTICAL_EXISTS"
        if not overwrite:raise Hold("HOLD_OUTPUT_DRIFT:"+path.name)
    fd,tmp=tempfile.mkstemp(prefix=".nox21-",dir=str(path.parent))
    try:
        with os.fdopen(fd,"wb") as w:
            w.write(data);w.flush();os.fsync(w.fileno())
        os.chmod(tmp,0o600)
        os.replace(tmp,path)
        df=os.open(str(path.parent),os.O_RDONLY)
        try:os.fsync(df)
        finally:os.close(df)
    finally:
        if os.path.lexists(tmp):os.unlink(tmp)
    return "STAGED"
def ensure_dir(path):
    if path.is_symlink():raise Hold("HOLD_DIR_SYMLINK")
    path.mkdir(mode=0o700,parents=False,exist_ok=True)
    if not path.is_dir() or path.is_symlink():
        raise Hold("HOLD_DIR_INVALID")
def lock(path):
    if path.is_symlink():raise Hold("HOLD_LOCK_SYMLINK")
    fd=os.open(str(path),os.O_RDWR|os.O_CREAT|getattr(os,"O_NOFOLLOW",0),0o600)
    file=os.fdopen(fd,"a+")
    try:fcntl.flock(file,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:
        file.close();raise Hold("HOLD_ALREADY_RUNNING")
    return file

def validate_spec(spec):
    if type(spec) is not dict or spec.get("schema")!="nox.onecanon.evolution-bridges.v21":
        raise Hold("HOLD_SPEC_SCHEMA")
    edges=spec.get("ten_typed_edges_for_every_canonical_id")
    feat=spec.get("features")
    if type(edges) is not list or len(edges)!=10 or \
       type(feat) is not list or len(feat)!=80 or \
       spec.get("status")!="RESEARCH_INFORMED_SPEC_NOT_NATIVE":
        raise Hold("HOLD_SPEC_COUNTS")
    if spec.get("source_registry",{}).get("git_blob")!=PINS[REG]:
        raise Hold("HOLD_SPEC_REG_PIN")
    if spec.get("source_registry",{}).get("entry_count")!=4524:
        raise Hold("HOLD_SPEC_REG_COUNT")
    if {x.get("slot") for x in edges}!=set(range(1,11)):
        raise Hold("HOLD_SPEC_EDGE_SLOTS")
    if len({x.get("cluster_id") for x in edges})!=10:
        raise Hold("HOLD_SPEC_TARGETS")
    sources=spec.get("sources")
    if type(sources) is not dict or len(sources)<10:
        raise Hold("HOLD_SPEC_SOURCES")
    for k,item in sources.items():
        if type(item) is not dict or not str(item.get("url","")).startswith("https://"):
            raise Hold("HOLD_SPEC_EXTERNAL_URL")
    IDs=set()
    for core in (f"C{x:02d}" for x in range(1,9)):
        rows=[x for x in feat if x.get("core")==core]
        if len(rows)!=10 or {x.get("slot") for x in rows}!=set(range(1,11)):
            raise Hold("HOLD_CORE_RESEARCH_10:"+core)
    for x in feat:
        ident=x.get("id")
        if type(ident) is not str or ident in IDs or not re.fullmatch(r"EVO-C0[1-8]-[0-9]{2}",ident):
            raise Hold("HOLD_FEATURE_DUPLICATE_OR_ID")
        IDs.add(ident)
        if x.get("source_key") not in sources or x.get("status")!="SPEC_PROPOSED_NOT_NATIVE":
            raise Hold("HOLD_FEATURE_PROVENANCE")
        if not x.get("mechanism") or not x.get("acceptance") or not x.get("links"):
            raise Hold("HOLD_FEATURE_UNBOUNDED")
    return edges

def validate_registry(reg,edges):
    if type(reg) is not dict or reg.get("schema")!="nox.supercode.registry.v12.4":
        raise Hold("HOLD_REGISTRY_SCHEMA")
    entries=reg.get("entries");n=reg.get("namespace_codes");op=reg.get("opcodes")
    if type(entries) is not list or len(entries)!=4524 or \
       type(n) is not dict or len(n)!=74 or \
       type(op) is not dict or len(op)!=38 or set(op.values())!=set(range(4097,4135)):
        raise Hold("HOLD_REGISTRY_COUNT_OR_OPCODE")
    codes={};numbers=set()
    for row in entries:
        ident=row.get("id");ns=row.get("ns")
        try:num=int(row.get("code64",""),16)
        except (ValueError,TypeError):raise Hold("HOLD_REGISTRY_CODE64") from None
        if type(ident) is not str or not ident or ident in codes or ns not in n or \
           num in numbers or not 0<num<2**64:
            raise Hold("HOLD_DUPLICATE_ID_OR_CODE64")
        codes[ident]=num;numbers.add(num)
    for j in range(1,33):
        if f"CL-{j:03d}" not in codes:
            raise Hold("HOLD_MISSING_CLUSTER")
    for j in range(1,16):
        if f"AUTO-{j:02d}" not in codes:
            raise Hold("HOLD_MISSING_AUTO")
    for edge in edges:
        if edge["cluster_id"] not in codes or edge["opcode_name"] not in op or \
           edge.get("status")!="CONTRACT_PROPOSED_NOT_WIRED":
            raise Hold("HOLD_INVALID_BRIDGE_ID_OPCODE")
    return codes,op

def build_overlay(reg,spec,regdata,specdata):
    edges=validate_spec(spec)
    codes,ops=validate_registry(reg,edges)
    target=[(codes[e["cluster_id"]],ops[e["opcode_name"]]) for e in edges]
    header=struct.pack(HEADER_FMT,MAGIC,21,len(codes),10,
                       hashlib.sha256(regdata).digest(),
                       hashlib.sha256(specdata).digest())
    recs=bytearray(header)
    for source in sorted(codes.values()):
        word=[source]
        for target_code,opcode in target:
            word.extend((target_code,opcode))
        recs.extend(struct.pack(REC_FMT,*word))
    data=bytes(recs)
    expected=struct.calcsize(HEADER_FMT)+4524*struct.calcsize(REC_FMT)
    if len(data)!=expected:
        raise Hold("HOLD_BINARY_LEN")
    # Numeric-only staging, no text marshalled into 52-byte live ABI.
    return data,{"schema":SCHEMA,"code64_count":4524,
                 "typed_links":45240,"core_research_specs":80,
                 "original_abi_mutated":False,"new_allowed_opcodes":0,
                 "binary_length":len(data),"binary_sha256":digest(data),
                 "source_registry_sha256":digest(regdata),
                 "evolution_spec_sha256":digest(specdata),
                 "state":"NUMERIC_OVERLAY_STAGED_NOT_WIRED"}

def patch_fairness(fleet):
    if fleet.count(OLD_GATE)!=1 or fleet.count(NEW_GATE)>0:
        raise Hold("HOLD_FLEET_CHANGE_CONTEXT")
    patch=fleet.replace(OLD_GATE,NEW_GATE,1)
    if patch.count(NEW_GATE)!=1 or patch.replace(NEW_GATE,OLD_GATE,1)!=fleet:
        raise Hold("HOLD_PATCH_NOT_REVERSIBLE")
    compile(patch,"<NOX_v21_offline_fairness_candidate>","exec")
    return patch

def source_only_candidate():
    # One reproducible semantic source patch proposed by independent PR #2284.
    # No model-authored code and NO auto-update of original live fleet.
    fleet=regular(REPO/FLEET)
    test=regular(REPO/FLEET_TEST)
    cand=patch_fairness(fleet)
    ensure_dir(REPAIR)
    proof={
        "base_source_git_blob":PINS[FLEET],
        "test_source_git_blob":PINS[FLEET_TEST],
        "test_count_expected":14,
        "edit":"REMOVE_ROLE_ORDINAL_CAPACITY_GATE",
        "original_sha256":digest(fleet),
        "candidate_sha256":digest(cand),
        "test_sha256":digest(test),
        "stage_only":True,
        "native_installed":False,
        "independent_judge_passed":False,
        "combank_accepted":False,
        "s03_replay":False,
        "sandbox_native_test":"NOT_EXECUTED_BY_V21",
        "source_ci_may_test_separately":True,
    }
    candidate_path=REPAIR/"nox_auto15_native_megafleet_v12_8.py"
    test_path=REPAIR/"test_nox_auto15_dynamic_lease_capacity.py"
    atomic(candidate_path,cand)
    atomic(test_path,test)
    atomic(REPAIR/"candidate.json",encode(proof))
    return proof

def source_proposal_state():
    loc=REPORTS/"nox_self_governance_v12_7.json"
    try:
        report=json.loads(regular(loc,700_000))
        if report.get("schema")!="nox.self.governance.v12.7":
            return {"status":"HOLD_C05_SCHEMA"}
        return {"status":"C05_PROPOSAL_READ_ONLY",
                "proposals_count":len(report.get("proposals",[]) or []),
                "source_status":str(report.get("metacognition_source","UNKNOWN"))[:60]}
    except (OSError,ValueError,Hold,TypeError):
        return {"status":"HOLD_C05_SOURCE_UNAVAILABLE"}

def native_cycle():
    native_source_gate()
    if stopped():raise Hold("HOLD_STOP")
    res=reserve()
    if not res["can_stage"]:raise Hold("HOLD_RESERVE")
    ensure_dir(WORK)
    with lock(LOCK):
        regbytes=regular(REPO/REG)
        specbytes=regular(REPO/SPEC)
        binary,mapping=build_overlay(json.loads(regbytes),json.loads(specbytes),regbytes,specbytes)
        mapping["output_action"]=atomic(OVERLAY,binary)
        repair=source_only_candidate()
        status={
          "schema":SCHEMA,"at":utc(),
          "status":"SOURCE_BRIDGES_AND_C08_CANDIDATE_STAGED_NOT_NATIVE",
          "overlay":mapping,"candidate":repair,
          "c05":source_proposal_state(),"resources":res,
          "native_15_tasks_accepted":"UNKNOWN",
          "production_core_rewritten":False,
          "independent_judge":"NOT_ATTESTED",
          "owner_grant":"NOT_READ_FROM_SOURCE_COMPILER",
          "combank":"NOT_ATTESTED","s03":"NOT_ATTESTED",
          "24h_soak":"NOT_ATTESTED",
          "source_spec_links_not_runtime_commands":True,
          "no_second_queue":True,"no_second_owner":True,
          "training_started":False,"deleted_files":0,
        }
        atomic(REPORT,encode(status),overwrite=True)
        print(json.dumps({"schema":SCHEMA,"status":status["status"],
              "code64":mapping["code64_count"],"typed_links":mapping["typed_links"],
              "binary_sha256":mapping["binary_sha256"],
              "candidate_sha256":repair["candidate_sha256"],
              "native_pass":False},sort_keys=True),flush=True)
        return 0

def supervisor_status():
    try:
        p=subprocess.run(["supervisorctl","status"],capture_output=True,
                          text=True,stdin=subprocess.DEVNULL,timeout=18)
    except (OSError,subprocess.TimeoutExpired):
        raise Hold("HOLD_SUPERVISOR_EXEC") from None
    if p.returncode:raise Hold("HOLD_SUPERVISOR_STATUS")
    return {f[0]:f[1] for l in p.stdout.splitlines()
            if len(f:=l.split())>=2}
def install_observer():
    native_source_gate()
    if stopped():raise Hold("HOLD_STOP")
    if not reserve()["can_stage"]:raise Hold("HOLD_RESERVE")
    state=supervisor_status()
    for name in state:
        if name.startswith("nox_onecanon_c08_") and name!=SERVICE:
            raise Hold("HOLD_C08_DUPLICATE_SERVICE")
    confdir=Path("/etc/supervisor/conf.d")
    if not confdir.is_dir() or confdir.is_symlink():
        raise Hold("HOLD_SUPERVISOR_CONFIG_DIRECTORY")
    if not sys.executable.startswith("/") or " " in sys.executable:
        raise Hold("HOLD_INTERPRETER_PATH")
    conf=confdir/(SERVICE+".conf")
    text=(f"[program:{SERVICE}]\n"
          f"command={sys.executable} -I -B {REPO/SELF} serve --interval 300\n"
          "directory=/workspace/nox\nuser=root\n"
          "autostart=true\nautorestart=true\nstartsecs=5\nstartretries=3\n"
          "stopsignal=TERM\nstopasgroup=true\nkillasgroup=true\n"
          "stopwaitsecs=10\n"
          "stdout_logfile=/workspace/nox/control_reports/nox_onecanon_c08_v21.log\n"
          "stdout_logfile_maxbytes=1MB\nstdout_logfile_backups=2\n"
          "redirect_stderr=true\n")
    expected=text.encode()
    if conf.is_symlink():raise Hold("HOLD_OBSERVER_CONFIG_SYMLINK")
    if conf.exists():
        if regular(conf,50000)!=expected:
            raise Hold("HOLD_OBSERVER_CONFIG_DRIFT")
        return {"state":"EXISTING_EXACT","supervisor":state.get(SERVICE,"UNKNOWN")}
    fd=os.open(conf,os.O_WRONLY|os.O_CREAT|os.O_EXCL|
               getattr(os,"O_NOFOLLOW",0),0o600)
    with os.fdopen(fd,"wb") as f:
        f.write(expected);f.flush();os.fsync(f.fileno())
    # Never run supervisorctl restart all, never replace owner services.
    p=subprocess.run(["supervisorctl","reread"],capture_output=True,
                     text=True,stdin=subprocess.DEVNULL,timeout=20)
    if p.returncode:raise Hold("HOLD_SUPERVISOR_REREAD")
    for line in p.stdout.splitlines():
        if line.strip() and not line.startswith(SERVICE+":"):
            raise Hold("HOLD_OTHER_PROGRAM_PENDING")
    p=subprocess.run(["supervisorctl","update",SERVICE],capture_output=True,
                     text=True,stdin=subprocess.DEVNULL,timeout=25)
    if p.returncode:raise Hold("HOLD_SUPERVISOR_UPDATE")
    return {"state":"INSTALL_REQUESTED_NOT_NATIVE_SOAK_PROOF",
            "supervisor":supervisor_status().get(SERVICE,"UNKNOWN")}

def serve(interval):
    native_source_gate()
    ensure_dir(WORK)
    running=[True]
    signal.signal(signal.SIGTERM,lambda *_:running.__setitem__(0,False))
    signal.signal(signal.SIGINT,lambda *_:running.__setitem__(0,False))
    with lock(MONITOR_LOCK):
        while running[0]:
            try:
                native_cycle()
            except Exception:
                # The outer loop does not reset STOP and never claims PASS.
                print(json.dumps({"schema":SCHEMA,"status":"HOLD_V21_CYCLE",
                                  "no_auto_release":True}),flush=True)
            for _ in range(interval):
                if not running[0]:break
                time.sleep(1)
    return 0

def mock_registry(spec):
    names=["CL","AUTO"]+[f"X{i:02d}" for i in range(1,73)]
    ns={x:i+1 for i,x in enumerate(names)}
    entries=[]
    for i in range(1,33):
        entries.append({"id":f"CL-{i:03d}","ns":"CL","code64":hex(10_000+i)})
    for i in range(1,16):
        entries.append({"id":f"AUTO-{i:02d}","ns":"AUTO","code64":hex(20_000+i)})
    for i in range(4524-len(entries)):
        entries.append({"id":f"X-{i:04d}","ns":names[(i+2)%74],
                        "code64":hex(100_000+i)})
    opnames={x["opcode_name"] for x in spec["ten_typed_edges_for_every_canonical_id"]}
    op={name:int(val) for name,val in zip(sorted(opnames),range(4097,4097+len(opnames)))}
    remaining=list(set(range(4097,4135))-set(op.values()))
    for i,val in enumerate(sorted(remaining)):
        op["TEST_FAKE_"+str(i)]=val
    return {"schema":"nox.supercode.registry.v12.4",
            "entries":entries,"namespace_codes":ns,"opcodes":op}
def selftest(specfile):
    specbytes=regular(specfile)
    spec=json.loads(specbytes)
    validate_spec(spec)
    reg=mock_registry(spec)
    data,stat_=build_overlay(reg,spec,encode(reg),specbytes)
    assert len(data)==struct.calcsize(HEADER_FMT)+4524*struct.calcsize(REC_FMT)
    fields=struct.unpack_from(HEADER_FMT,data,0)
    assert fields[0]==MAGIC and fields[1]==21 and fields[2]==4524 and fields[3]==10
    assert len(data)>450000 and stat_["typed_links"]==45240
    base=(b"def check(role,capacity,leases):\n    "+OLD_GATE+b"\n        return False\n    return True\n")
    patched=patch_fairness(base)
    assert patched!=base and NEW_GATE in patched and OLD_GATE not in patched
    for bad in (b"nothing",base+OLD_GATE):
        try:patch_fairness(bad);raise AssertionError("MUST_REJECT")
        except Hold:pass
    return {"schema":SCHEMA,"source_selftest":"PASS",
            "features":80,"registry_code64":4524,
            "proposed_numeric_bridges":45240,
            "binary_record_size":struct.calcsize(REC_FMT),
            "native_executed":False,
            "semantic_c08_proposal":"DETERMINISTIC_TARGETED_PATCH_NOT_LIVE"}
def main(argv=None):
    cli=argparse.ArgumentParser()
    cli.add_argument("mode",choices=("selftest","audit","once","install","serve"))
    cli.add_argument("--interval",type=int,default=300)
    args=cli.parse_args(argv)
    if args.mode=="selftest":
        print(json.dumps(selftest(Path(__file__).with_name("nox_v21_evolution_bridges.json")),
                         sort_keys=True));return 0
    if not 60<=args.interval<=3600:cli.error("interval 60..3600")
    try:
        if args.mode=="audit":
            native_source_gate()
            r={"schema":SCHEMA,"status":"READONLY_SOURCE_AUDIT",
               "stop":stopped(),"resource":reserve(),
               "overlay_present":OVERLAY.is_file() and not OVERLAY.is_symlink(),
               "report_present":REPORT.is_file() and not REPORT.is_symlink(),
               "no_native_task_acceptance_claim":True}
            print(json.dumps(r,sort_keys=True));return 0
        if args.mode=="once":return native_cycle()
        if args.mode=="install":
            res=install_observer()
            print(json.dumps({"schema":SCHEMA,**res,
                 "self_healing_native":"NOT_ATTESTED"},sort_keys=True))
            return 0
        return serve(args.interval)
    except (Hold,OSError,ValueError,TypeError,KeyError,struct.error) as exc:
        reason=str(exc) if isinstance(exc,Hold) else type(exc).__name__
        print(json.dumps({"schema":SCHEMA,"status":"HOLD_FAIL_CLOSED",
              "reason":reason[:150],"K1_FULL_AUTONOMY_PASS":False},sort_keys=True))
        return 75
if __name__=="__main__":
    raise SystemExit(main())
