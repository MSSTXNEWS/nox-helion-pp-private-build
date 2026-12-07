#!/usr/bin/env python3
"""NOX v12.10 independent K1 release receipt auditor. READ ONLY.
Never infer model inference or COMBANK success from a status string or HTTP 200.
No service, queue, model, supervisor or S03 modifications.
"""
import argparse, datetime as dt, hashlib, json, os, stat, sys
from pathlib import Path

ROOT=Path("/workspace/nox")
REPORTS=ROOT/"control_reports"
EXPECTED={
 "express":("NOX_EXPRESS_REINSTALL_V12_10.json","nox.release.express.v12.10"),
 "micro":("NOX_MICRO_FAST_V12_10.json","nox.micro.fastlane.v12.10"),
}
ROLES={"MIC-009","MIC-010","MIC-011","MIC-013"}
STOP=("STOP","STOP_ALL","stop.active","stop_global","NOX_STOP","owner_stop.active")
def read_json(path):
    if path.is_symlink(): raise ValueError("SYMLINK")
    with path.open("rb") as f:
        s=os.fstat(f.fileno())
        if not stat.S_ISREG(s.st_mode) or s.st_size>2_000_000: raise ValueError("BAD_FILE")
        return json.load(f)
def evaluate():
    out={"schema":"nox.release.receipt-audit.v12.10","checked_utc":
         dt.datetime.now(dt.timezone.utc).isoformat(),"status":"HOLD",
         "source_published_is_not_execution":True,"checks":{}}
    if ROOT.resolve()!=ROOT or not REPORTS.is_dir() or REPORTS.is_symlink():
        out["reason"]="K1_REPORT_DIRECTORY_UNAVAILABLE";return out
    stop=[n for n in STOP if (ROOT/"state"/n).exists()]
    out["checks"]["STOP"]={"active":stop,"pass":not stop}
    docs={}
    for key,(filename,schema) in EXPECTED.items():
        path=REPORTS/filename
        try:
            obj=read_json(path)
            if not isinstance(obj,dict) or obj.get("schema")!=schema:
                raise ValueError("SCHEMA_MISMATCH")
            docs[key]=obj
            out["checks"][key]={"receipt_present":True,"schema_matches":True,
                  "reported_status":obj.get("status","UNKNOWN"),
                  "completed":obj.get("completed","UNKNOWN")}
        except (OSError,ValueError,TypeError) as e:
            out["checks"][key]={"receipt_present":False,
                                 "reason":type(e).__name__}
    if len(docs)<2:
        out["reason"]="MISSING_OR_INVALID_NATIVE_RECEIPTS";return out
    exp,mic=docs["express"],docs["micro"]
    roles=mic.get("roles")
    if not isinstance(roles,dict) or set(roles)!=ROLES:
        out["reason"]="MICRO_ROLE_RECEIPT_MISMATCH";return out
    audit={}
    for role,rec in sorted(roles.items()):
        after=rec.get("after",{})
        service=rec.get("service",{})
        audit[role]={
          "weights_present":after.get("status")=="WEIGHTS_PRESENT_SHA_NOT_ATTESTED",
          "integrity_claim":rec.get("integrity","UNKNOWN"),
          "runtime_state":service.get("state","UNKNOWN"),
          "runtime_inference_proof":False,
          "actual_weight_SHA256_recomputed_here":False
        }
    out["checks"]["models"]=audit
    out["checks"]["express_backup"]={"present":isinstance(exp.get("backup"),dict),
           "external_rollback_verified":False}
    out["checks"]["COMBANK"]={"verified":False,"reason":"NO_NATIVE_ACCEPTANCE_RECEIPT"}
    out["checks"]["S03"]={"verified":False,"reason":"NO_REPLAY_OR_PERSISTENCE_PROOF"}
    out["checks"]["main_chat"]={"verified":False,"reason":"NO_INFERENCE_LATENCY_BASELINE"}
    out["checks"]["old_weights"]={"safe_to_delete":False,"deleted":exp.get("old_weights_deleted",0)}
    out["reason"]="SOURCE_OR_PARTIAL_RUNTIME_ONLY_E2E_ACCEPTANCE_NOT_ESTABLISHED"
    return out

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--audit",action="store_true",required=True)
    ap.parse_args()
    o=evaluate()
    print(json.dumps(o,ensure_ascii=False,sort_keys=True))
    sys.exit(0 if o["status"]=="ACCEPTED" else 75)
