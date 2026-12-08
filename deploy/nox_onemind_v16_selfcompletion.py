#!/usr/bin/env python3
"""NOX HELION OneMind v16: passport-led, native-gated self-completion.

Not a new queue, owner, judge, S03 store, or daemon.
This executable: verifies canonical source + 4524 Code64, creates and
tests one actual deterministic Python capability candidate from the
passport in a bounded staging area, reconciles runtime gaps, activates
the existing G0-G2 and AUTO15 via their pinned native installers, and
reads live Supervisor/OwnerPort/COMBANK evidence. Continuous operation
belongs to existing Supervisor/G2/owner and its fifteen workers.

Model-authored semantic code remains subject to existing trusted C08
ToolPort, sandbox, independent JUDGE, OwnerPort/CAS, STOP and COMBANK.
No arbitrary model text is executed. No automatic protected-core release.
Never declare physical work from CI, PID alone, or offline selftests.
"""
from __future__ import annotations
import argparse
import datetime as dt
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
import time

SCHEMA="nox.onemind.selfcompletion.v16"
ROOT=Path("/workspace/nox")
CHECKOUT=ROOT/"control_repo"
STATE=ROOT/"state"
REPORTS=ROOT/"control_reports"
STAGE=STATE/"nox_onemind_v16"
LOCK=STAGE/"run.lock"
INTENT=STAGE/"native_attempt.json"
RECEIPT=REPORTS/"NOX_ONEMIND_V16_NATIVE.json"
CANDIDATES=STAGE/"candidates"
PINS={
 "deploy/nox_supercode_v12_contract.json":"d8c0dce6d8be7173b8767b00b2b96c66a392f725",
 "deploy/nox_supercode_binary_v12_13.py":"ea4ae51ffad1dbc445e390d9ca03a4eb6ee10fc4",
 "deploy/nox_onemind_v15_unified_megaprint.py":"f250ad43cde3822d5243337bcfe8484288a800d4",
 "deploy/nox_k1_native_boot_v12.py":"57585ac6723bbf652f68a6769ebac64b697660ac",
 "deploy/nox_v136_auto15_native_24x7.py":"18511bb6d3b0f5837a9412da2782e043b9ea5a17",
 "deploy/nox_auto15_native_megafleet_v12_8.py":"313f798177fdb3c98781ccf0f1487635f52f4282",
 "deploy/nox_v137_global_readback.py":"b04d38d75ffd15a4e5ed09004abcc32b81210051",
 "deploy/nox_metacognition_v12.py":"9e3dac90faced175843796863d0bbc0834680410",
 "deploy/nox_v138_weight_tiers.json":"701791a8856182b38c27cdaae9d89110bbd4dc0e",
 "deploy/model_map.json":"f45b6bed31d3008762f4539ae68acc06b62f465f",
}
STOP=("STOP","STOP_ALL","stop.active","stop_global","NOX_STOP","owner_stop.active")
SOURCE_ONLY=("NO_NATIVE_TASK_ACCEPTANCE","NO_S03_REPLAY","NO_FULL_CONSCIOUSNESS_CLAIM")
class Hold(Exception):pass

def sha(buf):
    return hashlib.sha256(buf).hexdigest()
def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
def safe_file(path,max_bytes=2500000):
    if path.is_symlink() or not path.is_file():
        raise Hold("HOLD_NOT_A_REGULAR_FILE")
    fd=os.open(str(path),os.O_RDONLY|getattr(os,"O_NOFOLLOW",0))
    with os.fdopen(fd,"rb") as fp:
        meta=os.fstat(fp.fileno())
        if not stat.S_ISREG(meta.st_mode) or meta.st_size>max_bytes:
            raise Hold("HOLD_FILE_KIND_OR_SIZE")
        data=fp.read(max_bytes+1)
    if len(data)>max_bytes:raise Hold("HOLD_FILE_TOO_LARGE")
    return data
def git(*args):
    try:
        p=subprocess.run(["git","-C",str(CHECKOUT),*args],capture_output=True,
             text=True,timeout=15,stdin=subprocess.DEVNULL,check=False)
    except (OSError,subprocess.TimeoutExpired):
        raise Hold("HOLD_GIT_EXECUTION") from None
    if p.returncode:raise Hold("HOLD_GIT_RESULT")
    return p.stdout.strip()
def check_source():
    if os.geteuid()!=0:raise Hold("HOLD_NEEDS_NATIVE_ROOT")
    for p in (ROOT,CHECKOUT,STATE,REPORTS,CHECKOUT/".git"):
        if p.is_symlink() or not p.is_dir():raise Hold("HOLD_K1_DIRECTORY")
    if git("symbolic-ref","--quiet","--short","HEAD")!="ops-activate":
        raise Hold("HOLD_CONTROL_BRANCH")
    for path,pin in PINS.items():
        p=CHECKOUT/path
        if p.is_symlink() or not p.is_file():
            raise Hold("HOLD_PINNED_FILE_MISSING:"+Path(path).name)
        if git("rev-parse","HEAD:"+path)!=pin or \
           git("hash-object","--no-filters",str(p))!=pin:
            raise Hold("HOLD_SOURCE_SHA_DRIFT:"+Path(path).name)
    rel="deploy/"+Path(__file__).name
    if git("rev-parse","HEAD:"+rel)!=git(
            "hash-object","--no-filters",str(Path(__file__))):
        raise Hold("HOLD_V16_NOT_CURRENT")
def native_module(path,name):
    if path not in PINS:raise Hold("HOLD_UNKNOWN_MODULE")
    src=CHECKOUT/path
    if src.is_symlink() or not src.is_file():raise Hold("HOLD_MISSING_MODULE")
    spec=importlib.util.spec_from_file_location(name,str(src))
    if spec is None or spec.loader is None:raise Hold("HOLD_MODULE_SPEC")
    mod=importlib.util.module_from_spec(spec)
    sys.modules[name]=mod
    spec.loader.exec_module(mod)
    return mod
def registry_index(doc):
    if type(doc) is not dict or doc.get("schema")!="nox.supercode.registry.v12.4":
        raise Hold("HOLD_CANON_SCHEMA")
    rows=doc.get("entries");n=doc.get("namespace_codes");op=doc.get("opcodes")
    if type(rows) is not list or len(rows)!=4524 or \
       type(n) is not dict or len(n)!=74 or \
       type(op) is not dict or len(op)!=38 or \
       set(op.values())!=set(range(4097,4135)):
        raise Hold("HOLD_CANON_COUNTS")
    values={}
    codes=set()
    for r in rows:
        ident=r["id"]
        if ident in values:raise Hold("HOLD_DUPLICATE_ID")
        code=int(r["code64"],16)
        if code in codes:raise Hold("HOLD_DUPLICATE_CODE64")
        if type(ident) is not str or r["ns"] not in n:raise Hold("HOLD_NAMESPACE")
        values[ident]=code
        codes.add(code)
    for k in range(1,33):
        if ("CL-%03d"%k) not in values:raise Hold("HOLD_MISSING_CLUSTER")
    for k in range(1,16):
        if ("AUTO-%02d"%k) not in values:raise Hold("HOLD_MISSING_AUTO")
    return values,tuple(sorted(op.values()))
def gap_map(rows,model_census,service_census,owner_ok,worker_count):
    items=[]
    for row in rows:
        if type(row) is not dict:raise Hold("HOLD_PASSPORT_ROW")
        state=row.get("runtime_status","UNKNOWN")
        if state not in ("NATIVE_PROVEN","NATIVE_ACCEPTED","LIVE_VERIFIED"):
            ns=row["ns"]
            items.append(ns)
    by_ns={}
    for ns in items:by_ns[ns]=by_ns.get(ns,0)+1
    gaps={
      "P0_K1_NATIVE_RECEIPT":True,
      "P0_TRUSTED_OWNERPORT":not owner_ok,
      "P0_15_PHYSICAL_AUTO":worker_count!=15,
      "P0_15_ACCEPTED_ORIGINAL_TASKS":True,
      "P0_COMBANK_AND_S03_RESTART":True,
      "P1_C05_SEMANTIC_REPLAN":True,
      "P1_C08_REAL_CODER_SANDBOX":True,
      "P1_SUPERCODE_LIVE_AUTH_TRANSPORT":True,
      "P1_91_WEIGHT_SHA_AND_INFERENCE":model_census.get("files_missing")!=0 or
                                       model_census.get("files_unknown")!=0 or
                                       model_census.get("status","").startswith("HOLD"),
      "P1_18_SUPERVISOR_REBOOT_PROOF":service_census.get("reboot_test")!="PASS",
      "P1_COUNCIL_INDEPENDENT_3_WAVE":True,
      "P2_SWORN_TRANSLATOR_REAL_ENDPOINT":True,
      "P2_PIXEL_CURVE_REAL_IMAGE_OUTPUT":True,
      "P2_24H_SOAK_AND_BACKUP_RESTORE":True
    }
    return {"canonical_entries":len(rows),
            "source_or_unknown_total":len(items),
            "by_namespace":dict(sorted(by_ns.items())),
            "blockers":gaps,
            "new_task_ids_created":0,"authoritative_task_queue":"EXISTING"}
def code_candidate(registry):
    """Actually synthesize bounded Python from canonical numeric passport.

    Never turns human text, web content, or LLM suggestions into executable
    shell. Generated source is an ABI guard candidate, not an accepted fix.
    """
    codes,operations=registry
    codes32=tuple(codes["CL-%03d"%i] for i in range(1,33))
    if len(codes32)!=32 or len(set(codes32))!=32 or len(operations)!=38:
        raise Hold("HOLD_C08_GENERATION_INPUT")
    header=("#!/usr/bin/env python3\n"
            "# GENERATED by OneMind v16 C08 from canonical numeric registry.\n"
            "# Review-only skill candidate, no filesystem/network/tool effects.\n")
    body=("CORE_CLUSTER_CODE64="+repr(codes32)+"\n"
          "ALLOWED_OPS=frozenset("+repr(operations)+")\n"
          "def validate(cluster_code64,opcode,object_ref,task_ref,stop_epoch):\n"
          "    return (type(cluster_code64) is int and cluster_code64 in CORE_CLUSTER_CODE64\n"
          "        and type(opcode) is int and opcode in ALLOWED_OPS\n"
          "        and type(object_ref) is int and 0<object_ref<2**64\n"
          "        and type(task_ref) is int and 0<task_ref<2**64\n"
          "        and type(stop_epoch) is int and 0<=stop_epoch<2**32)\n"
          "def selftest():\n"
          "    assert len(CORE_CLUSTER_CODE64)==32 and len(ALLOWED_OPS)==38\n"
          "    assert len(set(CORE_CLUSTER_CODE64))==32\n"
          "    assert validate(CORE_CLUSTER_CODE64[0],4097,1,1,0)\n"
          "    assert not validate(0,4097,1,1,0)\n"
          "    assert not validate(CORE_CLUSTER_CODE64[0],9999,1,1,0)\n"
          "    assert not validate(CORE_CLUSTER_CODE64[0],4097,0,1,0)\n"
          "    assert not validate(CORE_CLUSTER_CODE64[0],4097,1,1,-1)\n"
          "    return True\n"
          "if __name__=='__main__':\n"
          "    import sys\n"
          "    if len(sys.argv)!=2 or sys.argv[1]!='--selftest':sys.exit(75)\n"
          "    selftest()\n"
          "    print('GENERATED_SOURCE_SELFTEST_PASS_NOT_NATIVE')\n")
    src=(header+body).encode("ascii")
    import ast
    ast.parse(src.decode("ascii"))
    return src
def candidate_selftest(source,allow_execute=False,path=None):
    if not source.startswith(b"#!/usr/bin/env python3\n"):
        raise Hold("HOLD_CANDIDATE_HEADER")
    if len(source)>20000 or b"import os" in source or b"subprocess" in source:
        raise Hold("HOLD_CANDIDATE_UNEXPECTED_SOURCE")
    import ast
    code=compile(source,"<generated-c08-source>","exec")
    if not allow_execute:return {"ast":"PASS","execution":"NOT_RUN","sha256":sha(source)}
    if path is None or not path.is_file() or path.is_symlink():
        raise Hold("HOLD_CANDIDATE_PATH")
    try:
        p=subprocess.run([sys.executable,"-I","-B",str(path),"--selftest"],
              stdin=subprocess.DEVNULL,capture_output=True,text=True,
              cwd=str(path.parent),timeout=12,check=False)
    except (OSError,subprocess.TimeoutExpired):
        raise Hold("HOLD_CANDIDATE_TEST_NO_RESULT")
    if p.returncode!=0 or "GENERATED_SOURCE_SELFTEST_PASS_NOT_NATIVE" not in p.stdout:
        raise Hold("HOLD_CANDIDATE_TEST_FAILED")
    return {"ast":"PASS","execution":"SOURCE_SELFTEST_PASS",
            "sha256":sha(source),"independent_judge":"NOT_YET",
            "owner_canary":"NOT_YET","combank":"NOT_YET"}
def atomic(path,data):
    if path.is_symlink() or path.parent.is_symlink() or not path.parent.is_dir():
        raise Hold("HOLD_WRITE_PATH")
    fd,temp=tempfile.mkstemp(prefix=".noxv16-",dir=str(path.parent))
    try:
        with os.fdopen(fd,"wb") as file:
            file.write(data);file.flush();os.fsync(file.fileno())
        os.chmod(temp,0o600);os.replace(temp,path)
        df=os.open(str(path.parent),os.O_RDONLY)
        try:os.fsync(df)
        finally:os.close(df)
    finally:
        if os.path.exists(temp):os.unlink(temp)
def no_replace(path,data):
    if path.is_symlink():raise Hold("HOLD_SYMLINK_CANDIDATE")
    if path.is_file():
        if safe_file(path,50000)!=data:raise Hold("HOLD_CANDIDATE_SOURCE_CONFLICT")
        return "ALREADY_IDENTICAL"
    if not path.parent.is_dir() or path.parent.is_symlink():
        raise Hold("HOLD_CANDIDATE_DIR")
    fd,temp=tempfile.mkstemp(prefix=".noxv16-stage-",dir=str(path.parent))
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(data);f.flush();os.fsync(f.fileno())
        os.chmod(temp,0o600)
        try:os.link(temp,path)
        except FileExistsError:
            if safe_file(path,50000)!=data:raise Hold("HOLD_CANDIDATE_RACE")
            return "ALREADY_IDENTICAL"
        return "CANDIDATE_STAGED"
    finally:
        if os.path.exists(temp):os.unlink(temp)
def ensure_dir(path):
    if path.is_symlink():raise Hold("HOLD_STAGE_SYMLINK")
    if not path.exists():path.mkdir(mode=0o700)
    if not path.is_dir():raise Hold("HOLD_STAGE_DIR")
def stops():
    return [s for s in STOP if any(os.path.lexists(str(p/s))
                                   for p in (STATE,ROOT))]
def native_command(path,mode,limit):
    start=time.time()
    try:
        p=subprocess.run([sys.executable,"-I","-B",str(CHECKOUT/path),mode],
             stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
             text=True,timeout=limit,check=False)
        return {"rc":p.returncode,"started":start,"stdout_sha256":sha(p.stdout.encode())}
    except (OSError,subprocess.TimeoutExpired):
        return {"rc":75,"started":start,"error":"POSSIBLE_EFFECT_UNKNOWN"}
def json_read(path,limit=3000000):
    try:
        obj=json.loads(safe_file(path,limit))
        return obj if type(obj) is dict else None
    except (Hold,OSError,ValueError,TypeError):
        return None
def system_boot_id():
    try:return safe_file(Path("/proc/sys/kernel/random/boot_id"),200).decode().strip()
    except (Hold,OSError,UnicodeError):return None
def physical_receipt_since(start):
    path=REPORTS/"NOX_V137_K1_GLOBAL_READBACK.json"
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_mtime<start-2:
            return None
        obj=json_read(path)
        if obj and obj.get("status")=="FLEET_15_PHYSICAL_OBSERVED_NOT_PRODUCTION_ACCEPTED":
            return obj
    except OSError:pass
    return None
def existing_owner(fleet):
    try:
        port=fleet.valid_owner()
        snap=port.read_attested_snapshot()
        flags=("native_attested","queue_is_incumbent","owner_cas_healthy",
               "stop_healthy","s03_healthy","combank_healthy")
        if type(snap)!=dict or snap.get("schema")!="nox.owner-auto15.v12":
            raise Hold("HOLD_OWNER_SCHEMA")
        if not all(snap.get(x) is True for x in flags):
            raise Hold("HOLD_OWNER_COMPONENTS")
        if snap.get("stop_active") is not False or \
           type(snap.get("sample_age_s")) not in (int,float) or \
           not 0<=snap["sample_age_s"]<=30:
            raise Hold("HOLD_OWNER_STOP_OR_STALE")
        return {"attested":True,"queue_revision":snap.get("queue_revision"),
                "owner_epoch":snap.get("owner_epoch"),
                "stop_epoch":snap.get("stop_epoch"),
                "ready_task_count":"NOT_PROBED_BY_READONLY"}, port
    except Exception as e:
        return {"attested":False,"reason":str(e)[:100] if isinstance(e,Hold)
                else type(e).__name__},None
def owner_exact_acceptances(fleet,port):
    """Only existing trusted OwnerPort can prove original TaskID outcomes.

    Does not claim S03 restore or invent successful completions.
    """
    if port is None:return {"owner_accepted":0,"S03_replay_verified":False}
    n=0
    for role in fleet.ROLES:
        try:
            old=fleet.readjson(fleet.worker_journal(role),32768)
            if type(old) is not dict or old.get("state")!="STARTED_WAIT_READBACK":
                continue
            res=fleet.reconcile(port,old)
            if res.get("state")=="RESOLVED_ACCEPTED":
                n+=1
        except Exception:
            pass
    return {"owner_accepted":n,
            "independent_combank_readback":"BY_INCUMBENT_OWNER_ONLY",
            "S03_replay_verified":False,
            "fifteen_distinct_taskids_proven":False}
def legacy_effects_hold():
    pending=STATE/"control_inflight.json"
    if pending.is_symlink() or not pending.is_file():return True
    payload=json_read(pending,150000)
    if payload is None or payload:return True
    v15_intent=STATE/"nox_onemind_v15"/"intent.json"
    if v15_intent.exists() and not (REPORTS/"NOX_ONEMIND_V15_UNIFIED_MEGAPRINT.json").is_file():
        return True
    return False
def explain_state():
    return {"stage":"SOURCE_SPEC_READY","autonomy":"K1_NATIVE_UNKNOWN",
            "subjective_consciousness":False,
            "no_second_queue":True,"accepted_subagents":"UNKNOWN",
            "safe_restart":"G0_G2_INCUMBENT_ONLY",
            "full_k1_reboot":"NOT_REQUESTED_BY_EXECUTOR"}
def selftest():
    mock={"CL-%03d"%i:(3<<32)|(100+i) for i in range(1,33)}
    mock.update({"AUTO-%02d"%i:(49<<32)|(50+i) for i in range(1,16)})
    src=code_candidate((mock,tuple(range(4097,4135))))
    info=candidate_selftest(src)
    assert info["ast"]=="PASS" and len(src)<20000
    assert code_candidate((mock,tuple(range(4097,4135))))==src
    try:code_candidate(({},tuple(range(4097,4135))));raise AssertionError()
    except (Hold,KeyError):pass
    assert native_module is not None
    assert len(STOP)==6 and len(PINS)>=8
    assert len(SOURCE_ONLY)==3
    return {"schema":SCHEMA,"status":"SOURCE_SELFTEST_PASS",
            "candidate_code_sha256":sha(src),
            "generated_source_bytes":len(src),
            "clusters":32,"canonical_opcode_count":38,
            "native_k1":"NOT_PROBED","15_workers":"NOT_PROBED",
            "selfwriting":"BOUNDED_TYPED_SOURCE_CANDIDATE_ONLY"}
def native_run():
    check_source()
    ensure_dir(STAGE);ensure_dir(CANDIDATES)
    if LOCK.is_symlink():raise Hold("HOLD_RUN_LOCK_SYMLINK")
    with LOCK.open("a+") as f:
        try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise Hold("HOLD_ALREADY_RUNNING")
        if stops():
            report={"schema":SCHEMA,"status":"HOLD_STOP_UNCHANGED",
                    "stop_count":len(stops()),"native_actions":[]}
            atomic(RECEIPT,(json.dumps(report,sort_keys=True)+"\n").encode())
            return report
        reg=json.loads(safe_file(CHECKOUT/"deploy/nox_supercode_v12_contract.json"))
        values,ops=registry_index(reg)
        v15=native_module("deploy/nox_onemind_v15_unified_megaprint.py","nox_v16_v15")
        fleet=native_module("deploy/nox_auto15_native_megafleet_v12_8.py","nox_v16_fleet")
        models=v15.native_model_census()
        services=v15.native_service_census()
        owner,port=existing_owner(fleet)
        start_sample={"boot_id":system_boot_id(),"timestamp":now(),
                      "stop_active":bool(stops())}
        try:previous=fleet.monitor_sample()
        except Exception:previous={"physical_worker_pids_verified":0,"state":"UNKNOWN"}
        # C08 writes actual deterministic candidate from canonical numeric source.
        generated=code_candidate((values,ops))
        name="nox_c08_passport_abi_"+sha(generated)[:16]+".py"
        candidate_path=CANDIDATES/name
        candidate_status=no_replace(candidate_path,generated)
        proof=candidate_selftest(generated,allow_execute=True,path=candidate_path)
        summary=gap_map(reg["entries"],models,services,owner["attested"],
                        previous.get("physical_worker_pids_verified",0))
        report={"schema":SCHEMA,"status":"SOURCE_CANDIDATE_CREATED_NOT_NATIVE_ACCEPTANCE",
                "start":start_sample,"candidate":{"path":str(candidate_path),
                     "stage":candidate_status,"verification":proof},
                "passport":summary,"model_census":models,"services":services,
                "owner":owner,"before":previous,"native_actions":[],
                "actual_auto_workers":0,"owner_verified_accepted_task_count":0,
                "S03_replay_verified":False,"fully_autonomous":False}
        try:
            free=os.statvfs(str(ROOT))
            gib=(free.f_bavail*free.f_frsize)/2**30
        except OSError:gib=0
        # Always provide readback, but don't repeat a possible previous effect.
        if gib<5:
            report["status"]="HOLD_DISK_BELOW_5GIB"
        elif INTENT.is_symlink() or INTENT.exists():
            report["status"]="HOLD_PRIOR_ATTEMPT_NO_REPLAY"
        elif legacy_effects_hold():
            report["status"]="HOLD_UNRECONCILED_PREVIOUS_POLL"
        else:
            intent={"schema":SCHEMA,"status":"POSSIBLE_NATIVE_EFFECT",
                    "start":now(),"boot_id":start_sample["boot_id"],
                    "candidate_sha256":proof["sha256"]}
            fd=os.open(str(INTENT),os.O_CREAT|os.O_EXCL|os.O_WRONLY|
                       getattr(os,"O_NOFOLLOW",0),0o600)
            with os.fdopen(fd,"wb") as f:
                data=(json.dumps(intent,sort_keys=True)+"\n").encode()
                f.write(data);f.flush();os.fsync(f.fileno())
            for source,flag,limit in (
                ("deploy/nox_k1_native_boot_v12.py","--once",300),
                ("deploy/nox_v136_auto15_native_24x7.py","--install",410)):
                if stops():
                    report["native_actions"].append({"script":source,"status":"HOLD_STOP"})
                    break
                rec=native_command(source,flag,limit)
                report["native_actions"].append({"script":source,**rec})
                if rec["rc"]!=0:break
            report["status"]="NATIVE_ATTEMPTED_READBACK_REQUIRED"
        # Polls are read-only and are safe even with an unresolved install.
        rec=native_command("deploy/nox_v137_global_readback.py","--once",150)
        report["readback_rc"]=rec["rc"]
        actual=physical_receipt_since(rec["started"]) if rec["rc"]==0 else None
        report["fresh_15_pid_receipt"]=actual is not None
        try:after=fleet.monitor_sample()
        except Exception:after={"physical_worker_pids_verified":0,"state":"UNKNOWN"}
        report["after"]=after
        report["actual_auto_workers"]=after.get("physical_worker_pids_verified",0)
        owner2,port2=existing_owner(fleet)
        report["owner_after"]=owner2
        acceptance=owner_exact_acceptances(fleet,port2)
        report.update({"owner_verified_accepted_task_count":acceptance["owner_accepted"],
                       "acceptance":acceptance})
        report["fifteen_physical_attested"]=bool(
            actual is not None and after.get("physical_worker_pids_verified")==15 and
            after.get("physically_running_native_gated_workers")==15)
        if report["fifteen_physical_attested"]:
            report["status"]="15_PHYSICAL_WORKERS_ATTESTED_NOT_15_TASKS"
        elif report["status"]=="NATIVE_ATTEMPTED_READBACK_REQUIRED":
            report["status"]="HOLD_NATIVE_PARTIAL_OR_UNKNOWN"
        report["completed_at"]=now()
        atomic(RECEIPT,(json.dumps(report,sort_keys=True,allow_nan=False)+"\n").encode())
        return report
def main(argv=None):
    ap=argparse.ArgumentParser()
    ap.add_argument("mode",choices=("selftest","audit","run"))
    mode=ap.parse_args(argv).mode
    if mode=="selftest":
        print(json.dumps(selftest(),sort_keys=True));return 0
    if mode=="audit":
        data={"schema":SCHEMA,"status":"READONLY_SOURCE_K1_UNKNOWN",
              "stops":len(stops()),"previous":json_read(RECEIPT),
              "summary":explain_state()}
        print(json.dumps(data,sort_keys=True));return 0
    try:
        res=native_run()
        print(json.dumps({"schema":SCHEMA,"status":res["status"],
              "physical_15":res.get("fifteen_physical_attested",False),
              "native_receipt":str(RECEIPT),"S03_replay":False,
              "combank_fifteen":False},sort_keys=True))
        return 0 if res.get("fifteen_physical_attested") else 75
    except (Hold,OSError,ValueError,TypeError,KeyError,ImportError) as err:
        code=str(err) if isinstance(err,Hold) else type(err).__name__
        print(json.dumps({"schema":SCHEMA,"status":"HOLD_FAIL_CLOSED",
              "reason":code[:120],"native_success_claimed":False},sort_keys=True))
        return 75
if __name__=="__main__":
    raise SystemExit(main())
