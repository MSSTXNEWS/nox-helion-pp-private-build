#!/usr/bin/env python3
"""NOX v12.7: continuous source-grounded operational self-governance.

A CPU-only analysis loop attached to existing metacognition and the 15-organ
passport. This is NOT a second S03, dispatcher, background LLM, queue, sentient
entity, privileged restart controller, or acceptance judge. It observes
canonical reports, detects unknowns and regressions, writes a bounded typed
improvement *proposal*, and leaves promotion to the incumbent
owner/STOP/CAS/independent COMBANK after reproducible tests.
"""
from __future__ import annotations
import argparse
import datetime as dt
import fcntl
import json
import os
from pathlib import Path
import signal
import stat
import tempfile
import time

SCHEMA="nox.self.governance.v12.7"
SELF="nox.selfview.operational.v12"
META="nox.metacognition.global.v12"
ORGAN="nox.organism.integrated-links.v12.6"
MAX_FILE=1_000_000
MAX_AGE=240
BLOCKERS={
 "DISK_BELOW_RESERVE":("GOV-001","LYM-001","P0","read exact free space + approved Lymph Tier1 candidates; do not delete S03/models"),
 "RAM_HEADROOM_LOW":("GOV-002","BDY-002","P0","disable new heavy admissions, yield to active chat, inspect process RSS"),
 "GPU_METRICS_UNKNOWN":("GOV-003","BDY-003","P1","restore native read-only VRAM evidence"),
 "GPU_TARGET_REACHED":("GOV-004","BRH-003","P0","defer non-foreground GPU roles; preserve MAIN"),
 "OWNER_NATIVE_UNBOUND":("GOV-005","ORG-NERVES","P0","unify exact owner CAS/STOP; no task issuance"),
 "STEP0_RECEIPTS_MISSING":("GOV-006","TASK-003","P1","test goal/dependency/acceptance 3-pass receipts"),
 "S03_AUTHORITATIVE_UNBOUND":("GOV-007","ORG-LONG-MEMORY","P0","verify S03 ACL+memory replay, do not create a shadow store"),
 "COMBANK_NATIVE_UNVERIFIED":("GOV-008","ORG-E2E","P0","verify independent acceptance receipt on exact TaskID/revision/artifact"),
 "CASCADE_GPU_LEASE_SPLIT":("GOV-009","ORG-NERVES","P0","unify cascade and V4 GPU lease; do not run concurrent workers"),
 "MODEL_POST_UNVERIFIED":("GOV-010","ORG-BREATH","P1","perform one gated native POST of compatible loaded model with STOP and p95"),
 "LIVE_SELFWORK_RELEASE_CONFLICT":("GOV-011","ORG-ACT","P0","review incumbent/live code diff, preserve original owner"),
 "CANON_SOURCE_UNKNOWN":("GOV-012","ORG-LONG-MEMORY","P1","find true source revision, no name-only task match"),
}
ALWAYS=[
 ("GOV-013","ORG-BRAIN","CRITIC→REVISION→FINAL_REVIEW before final publication"),
 ("GOV-014","ORG-BLOOD","typed outbox delivery, exact ack/sha and idempotent retry"),
 ("GOV-015","ORG-LYMPH","one cleaner only; orphan cache and old backup distinct"),
 ("GOV-016","ORG-GROWTH","staged code candidate→falsifier→regression→independent judge→rollback"),
 ("GOV-017","ORG-SLEEP","offline accepted-experience replay only; simulated hypotheses not facts"),
 ("GOV-018","ORG-NUTRITION","license/SHA/model provenance and no untrusted model code"),
 ("GOV-019","ORG-PERCEPTION","consented multimodal evidence; source/time/identity provenance"),
 ("GOV-020","ORG-HEART","heartbeats are observable status not task acceptance"),
]
def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
def safe_json(path,maximum=MAX_FILE):
    try:
        if path.is_symlink():return None
        fd=os.open(str(path),os.O_RDONLY|os.O_NONBLOCK|getattr(os,"O_NOFOLLOW",0))
        with os.fdopen(fd,"rb") as f:
            s=os.fstat(f.fileno())
            if not stat.S_ISREG(s.st_mode) or s.st_size>maximum:return None
            raw=f.read(maximum+1)
        if len(raw)>maximum:return None
        j=json.loads(raw)
        if isinstance(j,dict):return j
    except (OSError,ValueError,TypeError,json.JSONDecodeError):
        return None
    return None
def atomic(path,j):
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix=".nox-gov-",dir=str(path.parent))
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as o:
            json.dump(j,o,ensure_ascii=False,sort_keys=True,allow_nan=False)
            o.write("\n");o.flush();os.fsync(o.fileno())
        os.chmod(tmp,0o600);os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def evidence_age(report):
    try:
        t=dt.datetime.fromisoformat(report["observed_at_utc"].replace("Z","+00:00"))
        return max(0,(dt.datetime.now(dt.timezone.utc)-t).total_seconds())
    except (TypeError,KeyError,ValueError):
        return float("inf")
def evaluate(root):
    root=Path(root)
    meta=safe_json(root/"control_reports/nox_metacognition_v12.json")
    organs=safe_json(root/"control_repo/deploy/nox_organism_circulation_v12_6.json")
    micro=safe_json(root/"control_repo/deploy/nox_micro_runtime_policy_v12_6.json")
    source_fresh=bool(meta and meta.get("schema")==META and evidence_age(meta)<=MAX_AGE)
    org_fresh=bool(organs and organs.get("schema")==ORGAN and len(organs.get("organs",[]))==15)
    policy_fresh=bool(micro and micro.get("schema")=="nox.micro-runtime.policy.v12.6"
                      and len(micro.get("roles",[]))==28)
    blockers=set(meta.get("current_blockers",[])) if source_fresh else set()
    proposed=[]
    if not source_fresh:
        proposed.append({"id":"GOV-000","priority":"P0","owner":"C05","target":"ORG-GROWTH",
                         "cause":"SELFSTATE_STALE_OR_UNTRUSTED",
                         "next":"restore original read-only metacognition receipt; no inferred runtime health",
                         "state":"HOLD_DATA_NOT_ATTESTED"})
    for code,(ident,target,priority,action) in BLOCKERS.items():
        if code not in blockers:continue
        proposed.append({"id":ident,"priority":priority,"owner":"C05",
                         "target":target,"cause":code,"next":action,
                         "state":"PROPOSED_ONLY_NOT_ACCEPTED"})
    if org_fresh and policy_fresh:
        for ident,target,action in ALWAYS:
            proposed.append({"id":ident,"priority":"P2","owner":"C05",
                             "target":target,"cause":"PERIODIC_ACCEPTANCE_AUDIT",
                             "next":action,"state":"PROPOSED_ONLY_NOT_ACCEPTED"})
    status={
        "schema":SCHEMA,"observed_at_utc":utc(),
        "identity":"ONE_NOX_EXISTING_INCUMBENT_OWNER",
        "operational_continuity":"CPU_OBSERVATION_LOOP_ONLY",
        "subjective_consciousness_proven":False,
        "omniscience_claimed":False,
        "native_task_execution_authorized":False,
        "learning_weights_started":False,
        "drive_changed":False,
        "S03_written":False,
        "new_queue_created":False,
        "resource_policy":"MEASURED_CHAT_FIRST",
        "metacognition_source":"RECENT" if source_fresh else "HOLD",
        "organ_source":"VALID" if org_fresh else "HOLD",
        "micro_source":"VALID" if policy_fresh else "HOLD",
        "reported_blockers":sorted(blockers),
        "proposals":proposed[:40],
        "proposals_are_not_commands":True,
        "requirements_for_promotion":["authorized owner + STOP epoch + single TaskID lease",
             "exact source SHA and typed SuperCode contract","adversarial critic",
             "tested revision / negative regression","independent COMBANK",
             "cold-start rollback test"],
        "nox_answer_release":["CRITIC","REVISION","INDEPENDENT_REVIEW","FINAL"],
        "no_model_tokens_used":True
    }
    return status
def once(root):
    root=Path(root)
    result=evaluate(root)
    atomic(root/"control_reports/nox_self_governance_v12_7.json",result)
    atomic(root/"state/nox_self_governance_derived_v12_7.json",
           {k:result[k] for k in ("schema","observed_at_utc","metacognition_source",
                                  "organ_source","reported_blockers","proposals")})
    return {"schema":SCHEMA,"state":"PROPOSED_ONLY",
            "source":result["metacognition_source"],
            "count":len(result["proposals"]),
            "live_write_performed":False}
def main(argv=None):
    a=argparse.ArgumentParser()
    a.add_argument("--root",default="/workspace/nox")
    mode=a.add_mutually_exclusive_group(required=True)
    mode.add_argument("--once",action="store_true")
    mode.add_argument("--serve",action="store_true")
    a.add_argument("--interval",type=int,default=120)
    args=a.parse_args(argv)
    if not 60<=args.interval<=3600:a.error("interval 60..3600")
    root=Path(args.root)
    if not (root/"state").is_dir() or not (root/"control_reports").is_dir():
        raise SystemExit("HOLD_NOT_A_VERIFIED_NOX_ROOT")
    if args.once:
        print(json.dumps(once(root),ensure_ascii=False));return 0
    running=[True]
    signal.signal(signal.SIGTERM,lambda *_:running.__setitem__(0,False))
    signal.signal(signal.SIGINT,lambda *_:running.__setitem__(0,False))
    with (root/"state/nox_self_governance_v12_7.lock").open("a+") as lk:
        try:fcntl.flock(lk.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise SystemExit("HOLD_ALREADY_RUNNING")
        while running[0]:
            try:print(json.dumps(once(root),ensure_ascii=False),flush=True)
            except Exception as e:
                print(json.dumps({"schema":SCHEMA,"state":"HOLD",
                                  "error":type(e).__name__}),flush=True)
            for _ in range(args.interval):
                if not running[0]:break
                time.sleep(1)
    return 0
if __name__=="__main__":
    raise SystemExit(main())
