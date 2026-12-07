#!/usr/bin/env python3
"""NOX v13.4 K1 native megafinish.

One incumbent NOX supervisor/owner. Reconcile readback, then invoke the
already-pinned v13.3 owner-gated AUTO15 installer + five core-service restarts.
Does not reboot host, interrupt main GPU, overwrite live S03, create a second
queue, download unverified models, or delete user data/weights.
Only live K1 evidence can establish effects; all reports are HOLD unless proven.
"""
from __future__ import annotations
import argparse, datetime as dt, hashlib, json, os, re, stat, subprocess, sys
import tempfile, time
from pathlib import Path

ROOT=Path("/workspace/nox")
CHECKOUT=ROOT/"control_repo"
STATE=ROOT/"state"
REPORTS=ROOT/"control_reports"
OUT=REPORTS/"NOX_MEGAFINISH_V13_4.json"
LOCK=STATE/"nox_megafinish_v13_4.lock"
SCHEMA="nox.native.megafinish.v13.4"
SOURCE_SHA=re.compile(r"^[0-9a-f]{40}$")
PINNED={
    "deploy/nox_k1_megapatch_auto15_v13_3.py":"cfb7ff4766248fb5c5818f9c069adac148e2f68c",
    "deploy/nox_auto15_native_megafleet_v12_8.py":"313f798177fdb3c98781ccf0f1487635f52f4282",
    "deploy/nox_megarelease_v12_12.py":"3ca458f2fd71d531863b0f641957b17be97a9616",
    "deploy/nox_supercode_v12_contract.json":"d8c0dce6d8be7173b8767b00b2b96c66a392f725",
    "deploy/nox_autonomy_audit_v12_11.py":"b2c4bd026d1a1ce3af294960ae3e03ab10ed76e9",
    "deploy/nox_global_cleanup_v13_3.py":"5b4cbba7209991dcb756770f1feabf1e2745472e",
    "deploy/model_map.json":"f45b6bed31d3008762f4539ae68acc06b62f465f",
}
CORE=("nox_autonomic_a_v12","nox_autonomic_b_v12",
      "nox_autonomic_c_v12","nox_selfmodel_v1","nox_metacognition_v12")
STOP=("STOP","STOP_ALL","stop.active","stop_global","NOX_STOP","owner_stop.active")
STATUS_OK="15_NATIVE_GATED_WORKERS_AND_CORE_RESTARTED_NO_TASK_ACCEPTANCE_CLAIM"
REPORT_FILE="NOX_AUTO15_MEGA_V13_3.json"
MAX_RECEIPT_BYTES=1_000_000

class Hold(RuntimeError):pass

def utc():return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
def digest(data):return hashlib.sha256(data).hexdigest()

def regular(path,max_bytes=MAX_RECEIPT_BYTES):
    if path.is_symlink():raise Hold("HOLD_SYMLINK:"+path.name)
    fd=os.open(str(path),os.O_RDONLY|getattr(os,"O_NOFOLLOW",0))
    with os.fdopen(fd,"rb") as f:
        st=os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_size>max_bytes:
            raise Hold("HOLD_REGULAR_OR_SIZE:"+path.name)
        data=f.read(max_bytes+1)
    if len(data)>max_bytes:raise Hold("HOLD_FILE_OVERSIZED")
    return data

def js(path):
    obj=json.loads(regular(path))
    if type(obj) is not dict:raise Hold("HOLD_JSON_NOT_OBJECT")
    return obj

def write(report,folder=REPORTS,path=None):
    target=path or folder/"NOX_MEGAFINISH_V13_4.json"
    if not folder.is_dir() or folder.is_symlink() or target.is_symlink():
        raise Hold("HOLD_OUTPUT_DIRECTORY")
    fd,temp=tempfile.mkstemp(prefix=".nox-megafinish-",dir=str(folder))
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as file:
            json.dump(report,file,ensure_ascii=False,sort_keys=True,allow_nan=False)
            file.write("\n");file.flush();os.fsync(file.fileno())
        os.chmod(temp,0o600);os.replace(temp,target)
    finally:
        if os.path.exists(temp):os.unlink(temp)

def stop_gate():
    if not STATE.is_dir() or STATE.is_symlink():raise Hold("HOLD_NATIVE_STATE")
    active=[x for x in STOP if (STATE/x).exists()]
    if active:raise Hold("HOLD_ACTIVE_STOP")
    return "STOP_CLEAR_OBSERVED"

def native_gate():
    if ROOT.is_symlink() or ROOT.resolve()!=ROOT or not (CHECKOUT/".git").is_dir():
        raise Hold("HOLD_NATIVE_K1_CHECKOUT")
    if not REPORTS.is_dir() or REPORTS.is_symlink():
        raise Hold("HOLD_NATIVE_REPORTS")
    return stop_gate()

def git_blob(rel):
    path=CHECKOUT/rel
    if not path.is_file() or path.is_symlink():raise Hold("HOLD_MISSING_SOURCE:"+rel)
    def command(args):
        try:
            cp=subprocess.run(["git","-C",str(CHECKOUT),*args],capture_output=True,
                 text=True,timeout=12,check=False,stdin=subprocess.DEVNULL)
        except (OSError,subprocess.TimeoutExpired):
            raise Hold("HOLD_GIT_UNAVAILABLE")
        if cp.returncode:raise Hold("HOLD_GIT_EXIT:"+rel)
        return cp.stdout.strip()
    expected=command(["rev-parse","--verify","HEAD:"+rel])
    actual=command(["hash-object","--no-filters",str(path)])
    if not SOURCE_SHA.fullmatch(actual) or expected!=actual:
        raise Hold("HOLD_DIRTY_SOURCE:"+rel)
    return actual

def pin_all():
    verified={}
    for path,sha in PINNED.items():
        actual=git_blob(path)
        if actual!=sha:raise Hold("HOLD_PIN_MISMATCH:"+path)
        verified[path]=actual
    return verified

def canon_count():
    rows=json.loads(regular(CHECKOUT/"deploy/nox_supercode_v12_contract.json",3_000_000))
    entries=rows.get("entries")
    if type(entries) is not list or len(entries)!=4524:
        raise Hold("HOLD_SUPERCODE_COUNT")
    if len({x.get("id") for x in entries})!=4524 or len({x.get("code64") for x in entries})!=4524:
        raise Hold("HOLD_SUPERCODE_ID_UNIQUENESS")
    if len(rows.get("namespace_codes",{}))!=74:
        raise Hold("HOLD_SUPERCODE_NAMESPACE_COUNT")
    models=json.loads(regular(CHECKOUT/"deploy/model_map.json",3_000_000))
    if type(models) is not list or len(models)!=91:
        raise Hold("HOLD_MODEL_CATALOG_COUNT")
    return {"unique_ids":4524,"namespaces":74,"models":91}

def supervisor():
    try:
        cp=subprocess.run(["supervisorctl","status"],capture_output=True,text=True,
             timeout=12,check=False,stdin=subprocess.DEVNULL)
    except (OSError,subprocess.TimeoutExpired):
        return {"error":"HOLD_SUPERVISOR_UNAVAILABLE","services":{}}
    if cp.returncode:return {"error":"HOLD_SUPERVISOR_EXIT","services":{}}
    status={}
    for line in cp.stdout[:160_000].splitlines():
        p=line.split()
        if len(p)>=2 and p[0] in CORE:status[p[0]]=p[1]
    return {"services":{name:status.get(name,"UNKNOWN") for name in CORE},
            "all_core_running":all(status.get(name)=="RUNNING" for name in CORE)}

def safe_receipt():
    path=REPORTS/REPORT_FILE
    if not path.is_file() or path.is_symlink():
        return {"present":False,"status":"UNKNOWN"}
    try:
        obj=js(path);age=time.time()-path.stat().st_mtime
        return {"present":True,"schema_matches":obj.get("schema")=="nox.auto15.megapatch.v13.3",
                "status":obj.get("status","UNKNOWN"),"age_s":round(age,1),
                "worker_pids_verified":obj.get("worker_pids_verified"),
                "system_restarted":obj.get("system_restarted",False),
                "core_restarted_services":obj.get("core_restarted_services",[]),
                "native_combank_accepted":obj.get("native_combank_accepted",False)}
    except (OSError,TypeError,ValueError,Hold):
        return {"present":False,"status":"HOLD_UNTRUSTED_AUTO15_RECEIPT"}

def phase_chain():
    details={}
    for step in ("PREPARE","DOWNLOAD","BOOT","SMOKE","RETIRE","FINAL"):
        path=REPORTS/("NOX_V1212_"+step+".json")
        try:
            d=js(path)
            details[step]={"present":True,"schema_ok":d.get("schema")=="nox.native.release.stage.v12.12",
                           "status":d.get("status","UNKNOWN"),
                           "attempt_prefix":d.get("attempt","")[:8] if type(d.get("attempt")) is str else "",
                           "source_sha_prefix":d.get("source_sha256","")[:12] if type(d.get("source_sha256")) is str else ""}
        except (OSError,ValueError,TypeError,Hold):
            details[step]={"present":False,"status":"NOT_ATTESTED"}
    return details

def run_fleet_native():
    source=CHECKOUT/"deploy/nox_k1_megapatch_auto15_v13_3.py"
    started=time.time()
    try:
        cp=subprocess.run([sys.executable,"-I","-B",str(source),"--apply"],
            cwd=str(ROOT),stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,text=True,timeout=700,check=False)
        return {"exit_code":cp.returncode,"started_epoch":started,
                "stdout_sha256":digest(cp.stdout.encode("utf-8")),
                "stdout_bytes":len(cp.stdout)}
    except (OSError,subprocess.TimeoutExpired):
        return {"exit_code":124,"started_epoch":started,"error":"HOLD_FLEET_EXECUTION_OR_TIMEOUT"}

def validate_fleet(result,receipt,after):
    if result.get("exit_code")!=0:
        raise Hold("HOLD_NATIVE_AUTO15_EXECUTION")
    if not receipt.get("present") or not receipt.get("schema_matches"):
        raise Hold("HOLD_NATIVE_AUTO15_RECEIPT")
    if receipt.get("status")!=STATUS_OK or receipt.get("worker_pids_verified")!=15:
        raise Hold("HOLD_FIFTEEN_WORKERS_OR_RESTART")
    if receipt.get("native_combank_accepted") is not False:
        raise Hold("HOLD_UNEXPECTED_COMBANK_CLAIM")
    if receipt.get("system_restarted") is not True:
        raise Hold("HOLD_NO_CORE_RESTART_PROOF")
    if set(receipt.get("core_restarted_services") or [])!=set(CORE):
        raise Hold("HOLD_RESTART_TARGETS_MISMATCH")
    if not after.get("all_core_running"):
        raise Hold("HOLD_SUPERVISOR_CORE_NOT_RUNNING")
    return "CORE_5_RESTARTED_AUTO15_PIDS_15_COMBANK_UNVERIFIED"

def audit():
    x={"schema":SCHEMA,"observed_at":utc(),"status":"READ_ONLY",
       "source_published_is_not_execution":True,"native_combank_accepted":False}
    try:
        native_gate()
        x["source_sha256"]=digest(regular(Path(__file__)))
        x["pins"]=pin_all()
        x["canon"]=canon_count()
        x["supervisor"]=supervisor()
        x["previous_auto15"]=safe_receipt()
        x["previous_phases"]=phase_chain()
        x["status"]="READ_ONLY_NATIVE_CENSUS_NOT_FULL_ACCEPTANCE"
    except (OSError,ValueError,TypeError,Hold) as e:
        x["status"]="HOLD"
        x["reason"]=str(e) if isinstance(e,Hold) else type(e).__name__
    return x

def apply():
    record=audit()
    record["mode"]="APPLY"
    record["started_at"]=utc()
    record["backup_created"]=False
    record["host_rebooted"]=False
    record["models_deleted"]=0
    record["s03_written"]=False
    record["queue_created"]=False
    record["native_combank_accepted"]=False
    if record.get("status")!="READ_ONLY_NATIVE_CENSUS_NOT_FULL_ACCEPTANCE":
        return record
    try:
        # No AUTO15 installation or core restart without a native owner binding.
        binding=STATE/"nox_owner_auto15_binding.json"
        if binding.is_symlink() or not binding.is_file():
            raise Hold("HOLD_NATIVE_OWNER_BINDING_ABSENT")
        record["owner_binding_sha256"]=digest(regular(binding,128_000))
        stop_gate()
        result=run_fleet_native()
        record["native_executor"]=result
        stop_gate()
        current=safe_receipt()
        if (not current.get("present") or current.get("age_s",float("inf"))>720 or
            not (REPORTS/REPORT_FILE).stat().st_mtime>=result.get("started_epoch",0)-3):
            raise Hold("HOLD_STALE_NATIVE_FLEET_RESULT")
        record["fleet"]=current
        record["supervisor_after"]=supervisor()
        record["status"]=validate_fleet(result,current,record["supervisor_after"])
    except (OSError,ValueError,TypeError,Hold) as e:
        record["status"]="HOLD"
        record["reason"]=str(e) if isinstance(e,Hold) else type(e).__name__
    record["completed_at"]=utc()
    return record

def selftest():
    with tempfile.TemporaryDirectory() as d:
        folder=Path(d);path=folder/"result.json"
        case={"schema":SCHEMA,"status":"HOLD","native_combank_accepted":False}
        write(case,folder,path)
        assert js(path)==case
        actual={"exit_code":0}
        good={"present":True,"schema_matches":True,"status":STATUS_OK,
              "worker_pids_verified":15,"native_combank_accepted":False,
              "system_restarted":True,"core_restarted_services":list(CORE)}
        state={"all_core_running":True}
        assert validate_fleet(actual,good,state).startswith("CORE_5_")
        for changed in (
            {**good,"worker_pids_verified":14},
            {**good,"native_combank_accepted":True},
            {**good,"core_restarted_services":list(CORE[:-1])},
        ):
            try:validate_fleet(actual,changed,state)
            except Hold:pass
            else:raise AssertionError("BAD_FLEET_ACCEPTED")
    return {"status":"PASS_LOCAL_SELFTEST_NOT_K1",
            "checks":5,"native_k1":"NOT_PROBED"}

def main():
    parser=argparse.ArgumentParser()
    modes=parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--audit",action="store_true")
    modes.add_argument("--apply",action="store_true")
    modes.add_argument("--selftest",action="store_true")
    a=parser.parse_args()
    if a.selftest:
        print(json.dumps(selftest(),sort_keys=True));return 0
    if STATE.is_symlink() or not STATE.is_dir() or LOCK.is_symlink():
        print(json.dumps({"schema":SCHEMA,"status":"HOLD_STATE_OR_LOCK"}));return 75
    import fcntl
    with LOCK.open("a+") as fp:
        try:fcntl.flock(fp,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            print(json.dumps({"schema":SCHEMA,"status":"HOLD_PARALLEL_MEGA"}));return 75
        result=apply() if a.apply else audit()
        try:write(result)
        except (OSError,ValueError,Hold):
            result["status"]="HOLD"
            result["reason"]="HOLD_NATIVE_RECEIPT_WRITE"
        print(json.dumps(result,ensure_ascii=False,sort_keys=True),flush=True)
        return 0 if result["status"] in (
            "CORE_5_RESTARTED_AUTO15_PIDS_15_COMBANK_UNVERIFIED",
            "READ_ONLY_NATIVE_CENSUS_NOT_FULL_ACCEPTANCE") else 75

if __name__=="__main__":
    sys.exit(main())
