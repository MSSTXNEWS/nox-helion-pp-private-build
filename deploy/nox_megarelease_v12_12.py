#!/usr/bin/env python3
"""NOX v12.12 six-phase native release coordinator for the EXISTING K1 poller.

Phases: prepare -> download -> boot -> smoke -> retire -> final.
Every phase is a separate poller slot (< 850s) and consumes a fresh receipt
from its predecessor, bound to this exact source SHA and one random run nonce.
Fail closed on STOP, source drift, unavailable owner/resources, invalid receipts.
No extra queue, GPU owner or S03. No backups (explicit owner instruction).
Old excluded weights can be irreversibly deleted ONLY after native chat and
four model-weight proofs, never from mere download/health status.
"""
from __future__ import annotations
import argparse, datetime as dt, fcntl, hashlib, json, math, os, re
import secrets, signal, stat, subprocess, sys, tempfile, time
from pathlib import Path
import urllib.request, urllib.error

ROOT=Path("/workspace/nox")
DEPLOY=ROOT/"control_repo/deploy"
STATE=ROOT/"state"; REP=ROOT/"control_reports"
LOCK=STATE/"nox_v1212_release.lock"
RELEASE="NOX-V12.12-K1-20261207-R1"
SCHEMA="nox.native.release.stage.v12.12"
STOP=("STOP","STOP_ALL","stop.active","stop_global","NOX_STOP","owner_stop.active")
PHASES=("prepare","download","boot","smoke","retire","final")
BEFORE={"download":"prepare","boot":"download","smoke":"boot","retire":"smoke","final":"retire"}
SUCCEED={"prepare":"PREPARED","download":"MICRO_4_SHA_STAGED",
         "boot":"G0_G2_RUNNING","smoke":"CORE_SMOKE_OK_NOT_FULL_E2E",
         "retire":"STRICT_LEGACY_RETIRE_COMPLETED",
         "final":"CORE_RESTARTED_AND_CHAT_INFERRED_NOT_FULL_AUTONOMY"}
MICROS={"MIC-009":"silero-vad","MIC-010":"coderankembed-gguf",
        "MIC-011":"dinov2-small","MIC-013":"qwen3-reranker-0.6b"}
BOOT_SERVICES=("nox_autonomic_a_v12","nox_autonomic_b_v12",
  "nox_autonomic_c_v12","nox_control_poll","nox_channels",
  "nox_selfmodel_v1","nox_queue_watch_v1","nox_lymph",
  "nox_global_ops_v12","nox_metacognition_v12")
CAP=3_500_000
class Hold(Exception):pass

def utc():return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
def digest(data):return hashlib.sha256(data).hexdigest()
def source_sha():
    path=Path(__file__)
    if path.is_symlink() or not path.is_file():raise Hold("HOLD_COORDINATOR_SOURCE")
    return digest(path.read_bytes())
def stop():
    if ROOT.resolve()!=ROOT or not STATE.is_dir() or STATE.is_symlink():
        raise Hold("HOLD_OWNER_STATE_UNKNOWN")
    if any((STATE/name).exists() for name in STOP):
        raise Hold("HOLD_STOP_ACTIVE")
def preconditions():
    stop()
    if not (ROOT/"control_repo/.git").is_dir():
        raise Hold("HOLD_NO_EXISTING_K1_CHECKOUT")
    if not REP.is_dir() or REP.is_symlink():
        raise Hold("HOLD_NO_NATIVE_REPORT_DIRECTORY")
def regular(path, cap=CAP):
    if path.is_symlink():raise Hold("HOLD_SOURCE_SYMLINK")
    fd=os.open(str(path),os.O_RDONLY|getattr(os,"O_NOFOLLOW",0))
    with os.fdopen(fd,"rb") as f:
        m=os.fstat(f.fileno())
        if not stat.S_ISREG(m.st_mode) or m.st_size>cap:raise Hold("HOLD_FILE_TYPE_OR_SIZE")
        data=f.read(cap+1)
    if len(data)>cap:raise Hold("HOLD_OVERSIZE_SOURCE")
    return data
def read_json(path,cap=CAP):
    v=json.loads(regular(path,cap))
    if type(v) is not dict:raise Hold("HOLD_JSON_NOT_OBJECT")
    return v
def atomic(path,obj):
    if path.is_symlink() or path.parent.is_symlink() or not path.parent.is_dir():
        raise Hold("HOLD_RECEIPT_PATH")
    fd,tmp=tempfile.mkstemp(prefix=".nox-v1212-",dir=str(path.parent))
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(obj,f,ensure_ascii=False,sort_keys=True,allow_nan=False)
            f.write("\n");f.flush();os.fsync(f.fileno())
        os.chmod(tmp,0o600);os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def receipt_path(phase):return REP/("NOX_V1212_"+phase.upper()+".json")
def owner_tag():
    path=STATE/"nox_owner_auto15_binding.json"
    if not path.exists():return "UNBOUND"
    return digest(regular(path,128_000))
def source_identity():
    reg=read_json(DEPLOY/"nox_supercode_v12_contract.json",3_000_000)
    x=reg.get("entries")
    if not isinstance(x,list) or len(x)!=4524:
        raise Hold("HOLD_SUPERCODE_ID_COUNT")
    if len({a.get("id") for a in x})!=len(x) or len({a.get("code64") for a in x})!=len(x):
        raise Hold("HOLD_SUPERCODE_DUPLICATE")
    if len(reg.get("namespace_codes",{}))!=74:raise Hold("HOLD_NAMESPACE_DRIFT")
    if any(reg.get("counts",{}).get(k)!=n for k,n in
           (("MOD",91),("MIC",28),("ORG",15),("CO",8),("CL",32))):
        raise Hold("HOLD_CANON_DRIFT")
    models=json.loads(regular(DEPLOY/"model_map.json"))
    if not isinstance(models,list) or len(models)!=91 or len({x.get("name") for x in models})!=91:
        raise Hold("HOLD_MODEL_CATALOG_DRIFT")
    policy=read_json(DEPLOY/"nox_micro_runtime_policy_v12_6.json")
    if len(policy.get("roles",[]))!=28:raise Hold("HOLD_MICRO_ROLES_DRIFT")
    return {"id_count":4524,"models":len(models),"tiers":{
        k:sum(m.get("tier")==k for m in models) for k in ("vram","ram","cpu")},
        "registry_sha256":digest(regular(DEPLOY/"nox_supercode_v12_contract.json",3_000_000)),
        "model_map_sha256":digest(regular(DEPLOY/"model_map.json")),
        "micro_roles_sha256":digest(regular(DEPLOY/"nox_micro_runtime_policy_v12_6.json"))}
def resources():
    disk=os.statvfs(str(ROOT)); total=disk.f_blocks*disk.f_frsize
    free=disk.f_bavail*disk.f_frsize
    try:
        affinity=len(os.sched_getaffinity(0))
    except (OSError,AttributeError):affinity=os.cpu_count()
    quota=None;mem=None
    try:
        q=(Path("/sys/fs/cgroup")/"cpu.max").read_text().split()
        if len(q)==2 and q[0].isdigit() and q[1].isdigit():
            quota=int(q[0])/int(q[1])
    except (OSError,ValueError,ZeroDivisionError):pass
    try:
        b=Path("/sys/fs/cgroup")
        lim=(b/"memory.max").read_text().strip()
        if lim.isdigit():
            used=int((b/"memory.current").read_text().strip())
            mem=max(0,(int(lim)-used)/2**30)
    except (OSError,ValueError):pass
    return {"disk_free_gib":round(free/2**30,2),
            "disk_total_gib":round(total/2**30,2),
            "ram_headroom_gib":round(mem,2) if mem is not None else None,
            "cpu_quota":round(quota,3) if quota is not None else None,
            "affinity":affinity,
            "cpu_threads_effective":min(int(quota),affinity) if quota and affinity else None,
            "thread_budget_policy":"MEASURED_NOT_YET_ENFORCED"}
def run(argv,seconds):
    proc=None
    try:
        proc=subprocess.Popen(argv,cwd=str(ROOT),stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
            start_new_session=True)
        try:
            stdout,_=proc.communicate(timeout=seconds)
            return {"rc":proc.returncode,"timeout":False,
                    "stdout_sha256":digest(stdout),"stdout_bytes":len(stdout)}
        except subprocess.TimeoutExpired:
            try:os.killpg(proc.pid,signal.SIGKILL)
            except OSError:pass
            try:proc.communicate(timeout=5)
            except (OSError,subprocess.TimeoutExpired):pass
            return {"rc":124,"timeout":True}
    except OSError:return {"rc":125,"timeout":False}
def supervisor():
    try:
        r=subprocess.run(["supervisorctl","status"],cwd=str(ROOT),
            stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
            text=True,timeout=12,check=False)
        if r.returncode:return {"status":"HOLD_SUPERVISOR"}
        found={}
        for line in r.stdout[:200_000].splitlines():
            p=line.split()
            if len(p)>=2:found[p[0]]=p[1]
        return {"status":"OBSERVED","states":{n:found.get(n,"UNKNOWN") for n in BOOT_SERVICES},
                "core_running":all(found.get(n)=="RUNNING" for n in BOOT_SERVICES)}
    except (OSError,subprocess.TimeoutExpired):
        return {"status":"HOLD_SUPERVISOR"}
def require_prior(phase, nonce, binding, stamp, base):
    if phase not in BEFORE:raise Hold("HOLD_NO_PREDECESSOR")
    prev=BEFORE[phase]
    j=read_json(base/("NOX_V1212_"+prev.upper()+".json"))
    if (j.get("schema")!=SCHEMA or j.get("release_id")!=RELEASE or
        j.get("stage")!=prev or j.get("status")!=SUCCEED[prev] or
        j.get("attempt")!=nonce or j.get("source_sha256")!=stamp or
        j.get("owner_binding_sha256")!=binding):
        raise Hold("HOLD_PREVIOUS_PHASE_NOT_ACCEPTED_"+prev.upper())
    t=j.get("updated_epoch")
    if not isinstance(t,(int,float)) or not 0<=time.time()-t<3*3600:
        raise Hold("HOLD_PREVIOUS_PHASE_STALE_"+prev.upper())
    return j
def load_prepare():
    j=read_json(receipt_path("prepare"))
    if j.get("schema")!=SCHEMA or j.get("release_id")!=RELEASE or j.get("stage")!="prepare":
        raise Hold("HOLD_PREPARE_RECEIPT")
    if j.get("status")!="PREPARED":raise Hold("HOLD_PREPARE_NOT_ACCEPTED")
    if j.get("source_sha256")!=source_sha():raise Hold("HOLD_COORDINATOR_SOURCE_DRIFT")
    if not isinstance(j.get("attempt"),str) or not re.fullmatch(r"[a-f0-9]{24}",j["attempt"]):
        raise Hold("HOLD_ATTEMPT_ID")
    if time.time()-j.get("updated_epoch",0)>3*3600:
        raise Hold("HOLD_RELEASE_WINDOW_EXPIRED")
    if owner_tag()!=j.get("owner_binding_sha256"):
        raise Hold("HOLD_NATIVE_OWNER_BINDING_CHANGED")
    if j.get("source_registry")!=source_identity():
        raise Hold("HOLD_SOURCE_CATALOG_CHANGED")
    return j
def verify_micros(report, oldstamp):
    if report.get("schema")!="nox.micro.fastlane.v12.10":
        raise Hold("HOLD_MICRO_SCHEMA")
    if not isinstance(report.get("roles"),dict) or set(report["roles"])!=set(MICROS):
        raise Hold("HOLD_MICRO_FOUR_ROLES")
    if report.get("download_error"):raise Hold("HOLD_MICRO_DOWNLOADER_ERROR")
    for role,model in MICROS.items():
        row=report["roles"][role]
        if (row.get("name")!=model or
            row.get("after",{}).get("status")!="WEIGHTS_PRESENT_SHA_NOT_ATTESTED" or
            row.get("integrity")!="SHA_INDEPENDENTLY_CROSSCHECKED"):
            raise Hold("HOLD_MICRO_WEIGHT_NOT_PINNED_"+role)
    if report.get("status")!="EXPRESS_MINI_STAGE_AND_CPU_CONNECT_ATTEMPTED_NATIVE_E2E_UNVERIFIED":
        raise Hold("HOLD_MICRO_STAGE_PARTIAL")
    if oldstamp is not None and (REP/"NOX_MICRO_FAST_V12_10.json").stat().st_mtime<oldstamp-3:
        raise Hold("HOLD_MICRO_RECEIPT_STALE")
    return {"sha_verified_roles":sorted(report["roles"])}
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
OPENER=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
def local_json(port,route,body=None,timeout=12):
    url="http://127.0.0.1:"+str(port)+route
    data=json.dumps(body).encode() if body is not None else None
    headers={"Content-Type":"application/json"} if data else {}
    req=urllib.request.Request(url,method="POST" if data else "GET",
                              headers=headers,data=data)
    with OPENER.open(req,timeout=timeout) as response:
        if response.status!=200:raise Hold("HOLD_HTTP_NON_200")
        raw=response.read(260_000)
    if len(raw)>=260_000:raise Hold("HOLD_HTTP_OVERSIZED")
    return json.loads(raw)
def chat_probe(port):
    try:
        roster=local_json(port,"/v1/models",timeout=5)
        ids=[m.get("id") for m in (roster.get("data") or [])
             if isinstance(m,dict) and isinstance(m.get("id"),str)]
        if not ids:raise Hold("HOLD_NO_CHAT_MODEL_ID")
        # Never autoload a cold model during smoke: router could evict the live GPU chat.
        response=local_json(port,"/v1/chat/completions?autoload=false",{
            "model":ids[0],"messages":[{"role":"user","content":"Reply with READY"}],
            "max_tokens":24,"stream":False,"temperature":0.0},timeout=24)
        choices=response.get("choices") or []
        if not choices:raise Hold("HOLD_EMPTY_COMPLETIONS")
        msg=choices[0].get("message") or {}
        content=msg.get("content") or msg.get("reasoning_content") or ""
        if not isinstance(content,str) or not content.strip():
            raise Hold("HOLD_EMPTY_GENERATED_TEXT")
        return {"status":"REAL_CHAT_INFERENCE","port":port,
                "received_characters":len(content)}
    except (OSError,ValueError,TypeError,KeyError,Hold,urllib.error.URLError,TimeoutError):
        return {"status":"HOLD_REAL_CHAT_INFERENCE","port":port}
def micro_rehash():
    proof=DEPLOY/"nox_micro_weight_proof_v12_10.py"
    if not proof.is_file() or proof.is_symlink():raise Hold("HOLD_MICRO_PROOF_SOURCE")
    # Use subprocess, not import, because only one native source of weight truth.
    result={}
    for role,model in MICROS.items():
        stop()
        try:
            p=subprocess.run([sys.executable,"-I","-B",str(proof),"--verify",model],
                cwd=str(ROOT),stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,text=True,timeout=170,check=False)
            v=json.loads(p.stdout[-3000:])
            if (p.returncode!=0 or v.get("status")!="SHA_INDEPENDENTLY_CROSSCHECKED"
                or v.get("model")!=model or v.get("weight_file_count",0)<1):
                raise Hold("HOLD_MICRO_REHASH_"+role)
            result[role]={"status":"WEIGHTS_REHASHED_PINNED","files":v["weight_file_count"]}
        except (OSError,ValueError,TypeError,KeyError,subprocess.TimeoutExpired):
            raise Hold("HOLD_MICRO_REHASH_"+role)
    return result
def service_probe():
    # HTTP alone is insufficient; report signal only, never actual ownership proof.
    try:
        ret=local_json(8307,"/v1/embeddings",
            {"input":"def plus(a,b): return a+b"},timeout=12)
        vectors=ret.get("data") or []
        v=vectors[0].get("embedding") if vectors else None
        if not isinstance(v,list) or not v or len(v)>8192 or not all(
            isinstance(z,(int,float)) and math.isfinite(z) for z in v):
            raise Hold("HOLD_CODE_EMBED_VECTOR")
        return {"state":"REAL_VECTOR_RETURNED_OWNERSHIP_NOT_ATTESTED","dims":len(v)}
    except (OSError,ValueError,TypeError,KeyError,IndexError,Hold,TimeoutError,urllib.error.URLError):
        return {"state":"HOLD_CODE_EMBED_SERVICE"}
def report(phase,prepare,status,details):
    return {"schema":SCHEMA,"release_id":RELEASE,"stage":phase,
      "attempt":prepare["attempt"],"source_sha256":prepare["source_sha256"],
      "owner_binding_sha256":prepare["owner_binding_sha256"],
      "status":status,"updated":utc(),"updated_epoch":time.time(),
      "backup_created":False,"host_rebooted":False,
      "s03_modified":False,"queue_modified":False,
      "main_gpu_model_modified":False,"details":details}
def execute(phase):
    preconditions()
    if phase=="prepare":
        src=source_identity()
        if src["tiers"]!={"vram":18,"ram":29,"cpu":44}:
            raise Hold("HOLD_MODEL_TIER_DRIFT")
        sup=supervisor()
        if sup["status"]!="OBSERVED":raise Hold("HOLD_SUPERVISOR_NOT_AVAILABLE")
        rez=resources()
        if rez["disk_free_gib"]<43:
            raise Hold("HOLD_INSUFFICIENT_DISK_FOR_SAFE_STAGING")
        obj={"schema":SCHEMA,"release_id":RELEASE,"stage":"prepare",
         "attempt":secrets.token_hex(12),"source_sha256":source_sha(),
         "owner_binding_sha256":owner_tag(),"source_registry":src,
         "status":"PREPARED","updated":utc(),"updated_epoch":time.time(),
         "backup_created":False,"details":{"resources":rez,"supervisor":sup,
          "expected_stages":list(PHASES),
          "runtime_autonomy":"NOT_ATTESTED"}}
        atomic(receipt_path("prepare"),obj);return obj
    begin=load_prepare()
    nonce=begin["attempt"];stamp=begin["source_sha256"]
    prior=require_prior(phase,nonce,begin["owner_binding_sha256"],stamp,REP)
    details={"prior_stage":prior["stage"],"pre_source_sha":stamp,"resources_before":resources()}
    if phase=="download":
        start=time.time()
        ret=run([sys.executable,"-I","-B",str(DEPLOY/"nox_micro_fastlane_v12_10.py"),
                 "--apply"],750)
        details["executor"]=ret
        if ret["rc"]!=0:raise Hold("HOLD_NATIVE_MICRO_EXECUTOR")
        micro=verify_micros(read_json(REP/"NOX_MICRO_FAST_V12_10.json"),start)
        details.update(micro)
        status=SUCCEED[phase]
    elif phase=="boot":
        ret=run([sys.executable,"-I","-B",str(DEPLOY/"nox_no_backup_autostart_v12_11.py"),
                 "--apply"],520)
        details["executor"]=ret
        if ret["rc"]!=0:raise Hold("HOLD_NATIVE_BOOT_EXECUTOR")
        boots=read_json(REP/"NOX_AUTOSTART_V12_11.json")
        if boots.get("schema")!="nox.autostart.v12.11" or (
            boots.get("status")!="CORE_G0_G2_SUPERVISOR_RUNNING_NOT_E2E_ATTESTED"):
            raise Hold("HOLD_NATIVE_BOOT_RECEIPT")
        if not supervisor().get("core_running"):raise Hold("HOLD_G0_G2_NOT_RUNNING")
        details["owner_binding"]=boots.get("owner_binding")
        details["auto15_install_rc"]=(boots.get("auto15_install") or {}).get("rc")
        status=SUCCEED[phase]
    elif phase=="smoke":
        details["supervisor"]=supervisor()
        if not details["supervisor"].get("core_running"):raise Hold("HOLD_CORE_SERVICES_NOT_RUNNING")
        details["models"]=micro_rehash()
        details["chat"]=[chat_probe(8813),chat_probe(8104)]
        details["code_embedding"]=service_probe()
        if not any(x["status"]=="REAL_CHAT_INFERENCE" for x in details["chat"]):
            raise Hold("HOLD_NO_LIVE_CHAT_RESPONSE")
        status=SUCCEED[phase]
    elif phase=="retire":
        # Explicit user consent to no backups; delete only unregistered exact old names.
        details["purge_scope"]="UNREGISTERED_DEEPSEEK_V4.1_FLASH_AND_GPT_OSS_120B_ONLY"
        ret=run([sys.executable,"-I","-B",str(DEPLOY/"nox_strict_legacy_retire_v12_12.py"),
                 "--apply"],300)
        details["executor"]=ret
        if ret["rc"]!=0:raise Hold("HOLD_LEGACY_RETIRE_EXECUTOR")
        old=read_json(REP/"NOX_LEGACY_RETIRE_V12_11.json")
        if old.get("schema")!="nox.legacy.retire.v12.11" or old.get("status") not in (
                "DELETED_VERIFIED_SCOPE","NOTHING_TO_RETIRE"):
            raise Hold("HOLD_LEGACY_RETIRE_RECEIPT")
        details["deleted_objects"]=old.get("deleted_count")
        details["deleted_bytes"]=old.get("deleted_bytes")
        status=SUCCEED[phase]
    elif phase=="final":
        # Independent census must not be interpreted as a COMBANK receipt.
        report_a=run([sys.executable,"-I","-B",str(DEPLOY/"nox_autonomy_audit_v12_11.py"),
                      "--once"],80)
        details["native_census"]=report_a
        if report_a["rc"]!=0:raise Hold("HOLD_NATIVE_FINAL_CENSUS")
        details["supervisor"]=supervisor()
        details["chat"]=[chat_probe(8813),chat_probe(8104)]
        details["source_bound_council"]="SOURCE_ONLY_NOT_PRODUCTION_COMPLETION"
        details["combank"]="NOT_NATIVE_ACCEPTED"
        details["s03_replay"]="NOT_NATIVE_ATTESTED"
        details["15_workers_task_revisions"]="NOT_NATIVE_ATTESTED"
        if not details["supervisor"].get("core_running") or not any(
                x["status"]=="REAL_CHAT_INFERENCE" for x in details["chat"]):
            status="HOLD_CORE_RECHECK"
        else:
            status="CORE_RESTARTED_AND_CHAT_INFERRED_NOT_FULL_AUTONOMY"
        details["next_phase"]="NATIVE_OWNER_COMBANK_S03_WEB_AND_CODE_E2E"
    else:raise Hold("HOLD_PHASE")
    stop()
    details["resources_after"]=resources()
    result=report(phase,begin,status,details)
    atomic(receipt_path(phase),result)
    return result
def selftest():
    with tempfile.TemporaryDirectory() as d:
        base=Path(d)
        stamp="a"*64;attempt="b"*24;binding="UNBOUND"
        example={"schema":SCHEMA,"release_id":RELEASE,"stage":"download",
                 "attempt":attempt,"source_sha256":stamp,
                 "owner_binding_sha256":binding,"status":"MICRO_4_SHA_STAGED",
                 "updated_epoch":time.time()}
        atomic(base/"NOX_V1212_DOWNLOAD.json",example)
        o=require_prior("boot",attempt,binding,stamp,base)
        assert o["status"]=="MICRO_4_SHA_STAGED"
        try:require_prior("boot","c"*24,binding,stamp,base)
        except Hold:pass
        else:raise AssertionError("MIXED_ATTEMPTS_ACCEPTED")
        example["updated_epoch"]=time.time()-20000
        atomic(base/"NOX_V1212_DOWNLOAD.json",example)
        try:require_prior("boot",attempt,binding,stamp,base)
        except Hold:pass
        else:raise AssertionError("STALE_RECEIPT_ACCEPTED")
        example["updated_epoch"]=time.time()
        example["status"]="HOLD"
        atomic(base/"NOX_V1212_DOWNLOAD.json",example)
        try:require_prior("boot",attempt,binding,stamp,base)
        except Hold:pass
        else:raise AssertionError("HOLD_AS_SUCCESS")
    assert SUCCEED["final"]=="CORE_RESTARTED_AND_CHAT_INFERRED_NOT_FULL_AUTONOMY"
    assert "FULL_AUTONOMY" in SUCCEED["final"]
    return {"selftest":"PASS_RELEASE_NONCE_STALE_AND_HOLD_GATES",
            "K1":"NOT_PROBED","release_id":RELEASE}
def main():
    a=argparse.ArgumentParser()
    mode=a.add_mutually_exclusive_group(required=True)
    mode.add_argument("--phase",choices=PHASES)
    mode.add_argument("--selftest",action="store_true")
    args=a.parse_args()
    if args.selftest:
        print(json.dumps(selftest(),sort_keys=True),flush=True);return 0
    phase=args.phase
    try:
        preconditions()
        if LOCK.is_symlink():raise Hold("HOLD_RELEASE_LOCK_SYMLINK")
        with LOCK.open("a+") as lk:
            try:fcntl.flock(lk.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:raise Hold("HOLD_PARALLEL_RELEASE")
            outcome=execute(phase)
        print(json.dumps({"release":RELEASE,"phase":phase,"status":outcome["status"],
                          "attempt":outcome["attempt"],
                          "receipt":str(receipt_path(phase))},ensure_ascii=False),flush=True)
        return 0 if outcome["status"] in set(SUCCEED.values()) else 75
    except (OSError,ValueError,KeyError,TypeError,Hold,subprocess.TimeoutExpired) as e:
        why=str(e) if isinstance(e,Hold) else type(e).__name__
        try:
            if phase!="prepare":
                prior=load_prepare()
                atomic(receipt_path(phase),report(phase,prior,"HOLD",{"reason":why}))
            else:
                atomic(receipt_path("prepare"),{"schema":SCHEMA,"release_id":RELEASE,
                     "stage":"prepare","status":"HOLD","reason":why,"updated":utc(),
                     "updated_epoch":time.time()})
        except (OSError,ValueError,KeyError,Hold):
            pass
        print(json.dumps({"release":RELEASE,"phase":phase,
                          "status":"HOLD","reason":why},ensure_ascii=False),flush=True)
        return 75
if __name__=="__main__":sys.exit(main())
