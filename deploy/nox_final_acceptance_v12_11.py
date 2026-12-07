#!/usr/bin/env python3
"""NOX K1 final v12.11 readback of no-backup cleanup, micros and auto-start.
Native evidence only. No deletion, downloads, service changes, S03/queue or
COMBANK writes. A heartbeat or HTTP 200 is never final native acceptance.
"""
from __future__ import annotations
import argparse, datetime as dt, json, os, re, stat, subprocess, sys
from pathlib import Path
import tempfile, urllib.request, math
ROOT=Path("/workspace/nox");REPORTS=ROOT/"control_reports"
OUT=REPORTS/"NOX_FINAL_ACCEPTANCE_V12_11.json"
PROOF=ROOT/"control_repo/deploy/nox_micro_weight_proof_v12_10.py"
MODELS={"MIC-009":"silero-vad","MIC-010":"coderankembed-gguf","MIC-011":"dinov2-small","MIC-013":"qwen3-reranker-0.6b"}
STAGES={
 "retire":("NOX_LEGACY_RETIRE_V12_11.json","nox.legacy.retire.v12.11"),
 "micro":("NOX_MICRO_FAST_V12_10.json","nox.micro.fastlane.v12.10"),
 "autostart":("NOX_AUTOSTART_V12_11.json","nox.autostart.v12.11")}
NEEDED=("nox_autonomic_a_v12","nox_autonomic_b_v12","nox_autonomic_c_v12",
        "nox_control_poll","nox_channels","nox_selfmodel_v1","nox_queue_watch_v1",
        "nox_lymph","nox_global_ops_v12","nox_metacognition_v12")
STOP=("STOP","STOP_ALL","stop.active","stop_global","NOX_STOP","owner_stop.active")
def read_json(path,cap=4_000_000):
    if path.is_symlink():raise ValueError("SYMLINK")
    with path.open("rb") as f:
        s=os.fstat(f.fileno())
        if not stat.S_ISREG(s.st_mode) or s.st_size>cap:raise ValueError("BAD_SIZE")
        data=f.read(cap+1)
    if len(data)>cap:raise ValueError("TOO_LARGE")
    v=json.loads(data)
    if not isinstance(v,dict):raise ValueError("NOT_DICT")
    return v
def check_supervisor():
    try:
        p=subprocess.run(["supervisorctl","status"],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                         text=True,timeout=10,check=False)
        if p.returncode:return {"status":"HOLD_NO_SUPERVISOR"}
        found={}
        for line in p.stdout.splitlines():
            parts=line.split()
            if len(parts)>=2 and parts[0] in NEEDED:found[parts[0]]=parts[1]
        return {"status":"ALL_G0_G2_RUNNING_SUPERVISOR_ONLY"
                if all(found.get(n)=="RUNNING" for n in NEEDED) else "HOLD_G0_G2_INCOMPLETE",
                "states":{n:found.get(n,"UNKNOWN") for n in NEEDED}}
    except (OSError,subprocess.TimeoutExpired):
        return {"status":"HOLD_NO_SUPERVISOR"}
def physical_hashes():
    result={}
    for role,model in MODELS.items():
        state="HOLD_PROOF_CODE_MISSING"
        weight_count=0;size=0
        if PROOF.is_file() and not PROOF.is_symlink():
            try:
                p=subprocess.run([sys.executable,"-I","-B",str(PROOF),"--verify",model],
                                 stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                                 text=True,timeout=175,check=False,cwd=str(ROOT))
                x=json.loads(p.stdout[-2500:])
                if p.returncode==0 and x.get("status")=="SHA_INDEPENDENTLY_CROSSCHECKED":
                    state="WEIGHTS_SHA_VERIFIED_NOT_INFERENCE"
                    weight_count=x.get("weight_file_count",0);size=x.get("bytes_hashed",0)
                else:state="HOLD_WEIGHT_SHA_OR_SOURCE"
            except (OSError,ValueError,TypeError,subprocess.TimeoutExpired):
                state="HOLD_WEIGHT_REHASH_FAILED"
        result[role]={"model":model,"status":state,"weight_files":weight_count,"bytes_hashed":size,
                      "functional_inference_proven":False}
    return result
def coder_embed_probe():
    """Real fixed loopback embedding response, never external network."""
    import urllib.error
    uri="http://127.0.0.1:8307/v1/embeddings"
    try:
        req=urllib.request.Request(uri,data=b'{"input":"def add(a,b): return a+b"}',
                                   headers={"Content-Type":"application/json"},method="POST")
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(req,timeout=9) as r:
            if r.status!=200:raise ValueError("HTTP_NON_200")
            raw=r.read(128_000)
        item=json.loads(raw)["data"][0]["embedding"]
        if not isinstance(item,list) or not item or len(item)>8192:raise ValueError("NOT_EMBEDDING")
        if not all(isinstance(v,(int,float)) and math.isfinite(v) for v in item):
            raise ValueError("INVALID_VECTOR")
        return {"status":"REAL_EMBEDDING_INFERENCE_OBSERVED","dimensions":len(item)}
    except (OSError,ValueError,TypeError,KeyError,IndexError,urllib.error.URLError,TimeoutError):
        return {"status":"HOLD_NO_REAL_EMBEDDING_PROOF"}
def inspect():
    report={"schema":"nox.final.acceptance.v12.11",
       "observed_at":dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
       "status":"HOLD","source_is_not_runtime_proof":True,
       "local_only":True,"backup_created":False,"models_deleted_here":0}
    if ROOT.resolve()!=ROOT or not REPORTS.is_dir() or REPORTS.is_symlink():
        report["reason"]="HOLD_K1_REPORTS_UNAVAILABLE";return report
    report["active_stop"]=[s for s in STOP if (ROOT/"state"/s).exists()]
    for key,(name,schema) in STAGES.items():
        try:
            v=read_json(REPORTS/name)
            report[key]={"receipt":True,"schema_matches":v.get("schema")==schema,
                         "status":v.get("status","UNKNOWN")}
            if key=="retire":
                report[key]["objects_deleted"]=v.get("deleted_count")
                report[key]["bytes_deleted"]=v.get("deleted_bytes")
            if key=="micro":
                report[key]["roles"]=sorted((v.get("roles") or {}).keys())
            if key=="autostart":
                report[key]["owner_binding"]=v.get("owner_binding","UNKNOWN")
                report[key]["native_15_accepted"]=v.get("native_15_accepted",False)
        except (OSError,ValueError,TypeError):
            report[key]={"receipt":False,"status":"HOLD_MISSING_NATIVE_RECEIPT"}
    report["supervisor"]=check_supervisor()
    report["models"]=physical_hashes()
    report["code_embedding"]=coder_embed_probe()
    report["s03_persistence_replay"]="NOT_ATTESTED"
    report["combank_accepted"]="NOT_ATTESTED"
    report["main_chat_inference"]="NOT_ATTESTED"
    report["vision_and_reranker_e2e"]="NOT_ATTESTED"
    report["old_weight_retirement_complete"]=False
    if report["active_stop"]:
        report["reason"]="HOLD_STOP_ACTIVE"
    elif not all(report[s].get("receipt") and report[s].get("schema_matches")
                 for s in STAGES):
        report["reason"]="HOLD_NATIVE_STAGE_RECEIPTS_MISSING"
    else:
        report["reason"]="HOLD_INDEPENDENT_S03_COMBANK_AND_MODEL_E2E_INCOMPLETE"
    return report
def write(obj):
    if OUT.parent.is_symlink() or not OUT.parent.is_dir() or OUT.is_symlink():
        raise ValueError("HOLD_REPORT_DEST")
    fd,temp=tempfile.mkstemp(prefix=".nox-final-",dir=str(OUT.parent))
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(obj,f,ensure_ascii=False,sort_keys=True,allow_nan=False)
            f.write("\n");f.flush();os.fsync(f.fileno())
        os.chmod(temp,0o600);os.replace(temp,OUT)
    finally:
        if os.path.exists(temp):os.unlink(temp)
def selftest():
    with tempfile.TemporaryDirectory() as d:
        o=Path(d)/"receipt.json"
        x={"schema":"nox.final.acceptance.v12.11","status":"HOLD","combank_accepted":"NOT_ATTESTED"}
        o.write_text(json.dumps(x))
        assert read_json(o)["status"]=="HOLD"
    return {"selftest":"PASS_RECEIPT_SCHEMA_LOCAL_ONLY","K1":"NOT_PROBED"}
if __name__=="__main__":
    p=argparse.ArgumentParser()
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--audit",action="store_true")
    g.add_argument("--selftest",action="store_true")
    a=p.parse_args()
    o=selftest() if a.selftest else inspect()
    if a.audit:
        try:write(o)
        except (OSError,ValueError):
            o["status"]="HOLD";o["reason"]="HOLD_RECEIPT_WRITE"
    print(json.dumps(o,ensure_ascii=False,sort_keys=True),flush=True)
    sys.exit(0 if a.selftest else 75)
