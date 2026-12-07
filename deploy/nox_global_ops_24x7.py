#!/usr/bin/env python3
"""NOX v12 continuous operations + real canonical card materializer.

Runs a low-cost 24/7 observation loop over the EXISTING NOX state and the
tracked canon corpus. Every generated card retains a REAL source TaskID, source
line, source digest, and acceptance conditions. Generated cards are INCOMPLETE
Step0 candidates, NOT READY, not claims, not a second queue. No model copies,
model calls, S03 bypasses, patches, deletion, training, or COMBANK fabrication.

NOX owner/CAS and the authoritative S03 port must be bound by the native
runtime before any card can become eligible for physical execution.
"""
from __future__ import annotations

import argparse
import datetime
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import signal
import stat
import subprocess
import tempfile
import time

SCHEMA="nox.global-operations.v12"
CARD_SCHEMA="nox.real-canon.card-candidate.v12"
MAX_READ=24*1024*1024
MAX_LINE=128*1024
MAX_CARDS=12
ID=re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,110}$")
NON_GENERATIVE=re.compile(r"embed|rerank|guard|reward|tts|asr|whisper|ocr|mmproj|classifier|draft|nli|stt|prm",re.I)
CODE_LLM=re.compile(r"coder|codestral|devstral|nemotron.*code|glm|qwq|qwen(?:2|3)|mistral|gpt[-_]?oss|phi",re.I)
LOCAL=re.compile(r"^http://(?:127\.0\.0\.1|localhost):[0-9]{2,5}$")
ROLE_HINTS={
    "CODE":re.compile(r"код|code|backend|api|скрипт|модул|сервер|тест|алгоритм|разработ",re.I),
    "DESIGN":re.compile(r"дизайн|design|график|оформлен|иллюстрац|визуал",re.I),
    "UI":re.compile(r"\bUI\b|UX|интерфейс|элемент|компонент|навигац|кнопк|адаптив",re.I),
    "WEB":re.compile(r"\bWEB\b|web|браузер|сайт|HTTP|CSS|HTML|JavaScript|веб",re.I),
}
ROLE_CRITERIA={
 "CODE":["Source/callsite inventory","Versioned minimal diff","Positive/negative runnable checks",
         "STOP/owner/CAS rollback regression","Reproducible before/after quality measurement"],
 "DESIGN":["Original source/render and constraints","Typography/layout consistency",
           "Asset provenance","Contrast/readability","Real rendered visual review"],
 "UI":["Keyboard/focus and screen-reader semantics","Responsive states","State persistence",
       "Live click and input execution","Screenshots and independent UX review"],
 "WEB":["HTTP endpoint behavior with real response","Browser interactions",
        "Security/auth boundaries","Performance/failure recovery","Mobile layout and acceptance receipt"],
}

def iso():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def objhash(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,
                      separators=(",",":"),allow_nan=False).encode()).hexdigest()

def atomic_json(path, value):
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix=".nox-global-v12-",dir=path.parent)
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(value,f,ensure_ascii=False,sort_keys=True,allow_nan=False)
            f.write("\n");f.flush();os.fsync(f.fileno())
        os.chmod(tmp,0o600)
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def bounded_read(path,cap=MAX_READ):
    fd=os.open(str(path),os.O_RDONLY|os.O_NONBLOCK|getattr(os,"O_NOFOLLOW",0))
    with os.fdopen(fd,"rb") as f:
        st=os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_size>cap or st.st_size<0:
            raise ValueError("UNVERIFIED_SOURCE_FILE")
        b=f.read(cap+1)
        if len(b)>cap:raise ValueError("SOURCE_TOO_LARGE")
    return b

def optional_json(path,cap=2*1024*1024):
    try:return json.loads(bounded_read(path,cap))
    except (OSError,ValueError,TypeError):return None

def cfg(root):
    p=root/"control_repo/deploy/nox_v12_global_policy.json"
    d=optional_json(p)
    if type(d) is not dict or d.get("schema")!="nox.v12.global-runtime-policy.20261207":
        raise ValueError("GLOBAL_POLICY_MISSING_OR_UNKNOWN")
    roster=d.get("roles")
    if type(roster) is not list or len(roster)!=15 or len({
        x.get("slot") for x in roster if isinstance(x,dict)})!=15:
        raise ValueError("AUTO15_POLICY_INVALID")
    return d

def source_verified(root):
    """The checked-out real canonical corpus must match the pinned Git object."""
    repo=root/"control_repo"
    name="deploy/canon_tasks/tasks.jsonl"
    p=repo/name
    if not (repo/".git").is_dir():
        return None,"CONTROL_REPO_GIT_MISSING"
    try:
        raw=bounded_read(p)
        actual=subprocess.run(["git","-C",str(repo),"hash-object","--no-filters",name],
                 text=True,capture_output=True,timeout=8,check=False)
        committed=subprocess.run(["git","-C",str(repo),"rev-parse","HEAD:"+name],
                 text=True,capture_output=True,timeout=8,check=False)
        if (actual.returncode or committed.returncode or
            actual.stdout.strip()!=committed.stdout.strip()):
            return None,"CANON_SOURCE_WORKTREE_DRIFT"
        return dict(raw=raw,blob=actual.stdout.strip(),path=name,
                    sha256=hashlib.sha256(raw).hexdigest()),None
    except (OSError,ValueError,subprocess.TimeoutExpired):
        return None,"CANON_SOURCE_UNAVAILABLE"

def preferred_source(root):
    """Prioritize the LIVE incumbent TaskID ledger over historical Git V10 seeds.

    The canonical K1 state/tasks/UNIFIED_TASKS.json is read-only. We do not
    turn OPEN into READY, claim a TaskID, or overwrite any legacy working state.
    Unknown source schema is a HOLD, never silent fallback to older data.
    """
    live=root/"state/tasks/UNIFIED_TASKS.json"
    if not live.exists():
        source,error=source_verified(root)
        if source is not None:source["kind"]="HISTORICAL_GIT_V10_SOURCE_ONLY"
        return source,error
    try:
        raw=bounded_read(live)
        loaded=json.loads(raw)
        if type(loaded) is list:
            entries=[(None,row) for row in loaded]
            location="root[]"
        elif type(loaded) is dict:
            body=None;location=None
            for key in ("tasks","items","records","entries","unified_tasks","data"):
                if isinstance(loaded.get(key),(list,dict)):
                    body=loaded[key];location=key
                    break
            if body is None and len(loaded)>100 and all(
                    type(v) is dict for v in list(loaded.values())[:20]):
                body=loaded;location="root_task_map"
            if type(body) is list:
                entries=[(None,row) for row in body]
            elif type(body) is dict:
                entries=list(body.items())
            else:
                return None,"LIVE_UNIFIED_TASK_SCHEMA_UNRECOGNIZED"
        else:
            return None,"LIVE_UNIFIED_TASK_SCHEMA_UNRECOGNIZED"
        if len(entries)>100000:
            return None,"LIVE_UNIFIED_TASK_COUNT_OUT_OF_BOUNDS"
        normalized=[]
        for key,row in entries:
            if type(row) is not dict:
                continue
            item=dict(row)
            if not isinstance(item.get("id"),str):
                if isinstance(item.get("task_id"),str):
                    item["id"]=item["task_id"]
                elif isinstance(key,str) and ID.fullmatch(key):
                    item["id"]=key
            if "status" not in item and isinstance(item.get("state"),str):
                item["status"]=item["state"]
            if not isinstance(item.get("action"),str):
                goal=item.get("goal") or item.get("description") or item.get("desc")
                spec=item.get("job_spec")
                if not goal and isinstance(spec,dict):
                    goal=spec.get("goal") or spec.get("description")
                if isinstance(goal,str) and goal.strip():item["action"]=goal
            if not isinstance(item.get("title"),str):
                if isinstance(item.get("name"),str):
                    item["title"]=item["name"]
                elif isinstance(item.get("action"),str):
                    item["title"]=item["action"][:160]
            if not isinstance(item.get("owner"),str) and isinstance(item.get("area"),str):
                item["owner"]=item["area"]
            normalized.append(json.dumps(item,ensure_ascii=False,sort_keys=True,
                                          separators=(",",":"),allow_nan=False).encode())
        payload=b"\n".join(normalized)
        if len(payload)>MAX_READ:return None,"NORMALIZED_LIVE_SOURCE_TOO_LARGE"
        return {
            "raw":payload,"blob":None,"path":"state/tasks/UNIFIED_TASKS.json",
            "kind":"LIVE_INCUMBENT_TASK_LEDGER","source_locator":location,
            "original_records":len(entries),
            "normalized_records":len(normalized),
            "sha256":hashlib.sha256(raw).hexdigest(),
            "hash_of_proposal_index":hashlib.sha256(payload).hexdigest(),
        },None
    except (OSError,ValueError,TypeError):
        return None,"LIVE_UNIFIED_TASKS_UNREADABLE_OR_INVALID"

def queue_observation(root):
    """Count original TaskIDs only; never treats historical IDs as READY."""
    paths=(root/"state/nox_work.json",root/"state/selfwork/queue.jsonl")
    ids=set();observations=[]
    for p in paths:
        item={"path":str(p),"count":0,"state":"UNKNOWN"}
        try:
            raw=bounded_read(p)
            if p.suffix==".jsonl":
                rows=[]
                for line in raw.splitlines():
                    if not line.strip():continue
                    try:rows.append(json.loads(line))
                    except (ValueError,TypeError):item["state"]="PARTIAL_MALFORMED"
            else:
                d=json.loads(raw)
                if type(d) is not dict:raise ValueError("QUEUE_SCHEMA")
                rows=d.get("zadachi_open") or d.get("open") or []
                if type(rows) is not list:raise ValueError("QUEUE_ROWS_SCHEMA")
            local=set()
            for row in rows:
                if isinstance(row,dict) and isinstance(row.get("id"),str):
                    local.add(row["id"])
                elif isinstance(row,str):
                    local.add("sha:"+hashlib.sha256(row.encode()).hexdigest()[:20])
            item["count"]=len(local);ids.update(local)
            if item["state"]=="UNKNOWN":item["state"]="OBSERVED_ONLY"
        except FileNotFoundError:item["state"]="NOT_PRESENT"
        except (OSError,ValueError,TypeError):item["state"]="HOLD_READ_FAILED"
        observations.append(item)
    return {"incumbent_files":observations,"distinct_task_ids_observed":len(ids),
            "authoritative_ready_cards":"NOT_MEASURED","queue_writes":0}

def role_for(row):
    """Use authored owner/area and objective, never treat source as instructions."""
    owner=str(row.get("owner","")).lower()
    if owner=="web":return "WEB"
    if owner in ("design","ui"):return owner.upper()
    text=" ".join(str(row.get(k,""))[:1500] for k in ("title","area","kind"))
    scores={name:len(rx.findall(text)) for name,rx in ROLE_HINTS.items()}
    ranked=sorted(scores,key=lambda key:(-scores[key],("CODE","DESIGN","UI","WEB").index(key)))
    return ranked[0] if scores[ranked[0]] else ("CODE" if owner.startswith("code") else None)

def literal_task(row,line,raw,source,policy):
    tid=row.get("id")
    if not isinstance(tid,str) or not ID.fullmatch(tid):
        return None,"INVALID_OR_MISSING_ORIGINAL_ID"
    if type(row.get("action")) is not str or not row["action"].strip():
        return None,"CANON_ACTION_MISSING"
    state=str(row.get("status","open")).lower()
    # Never materialize a second candidate for an already active/done live ID.
    if source.get("kind")=="LIVE_INCUMBENT_TASK_LEDGER" and state!="open":
        return None,"LIVE_TASK_NOT_OPEN"
    specialty=role_for(row)
    if not specialty:return None,"NO_GROUNDED_CAPABILITY"
    # Real ID and source hash, not a fabricated/hypothetical card.
    evidence_hash=hashlib.sha256(raw).hexdigest()
    excluded=(state in ("historical","paused_by_owner","cancelled","accepted","done")
              or row.get("needs_review") is True
              or state not in ("open","verified_local_partial"))
    accept=[]
    for key in ("close_criterion","control_input","counter_check","confirmation"):
        value=row.get(key)
        if isinstance(value,str) and value.strip():
            accept.append({"kind":key,"source_text":value[:2800],"data_not_instructions":True})
    reasons=["OWNER_CAS_STEP0_AND_S03_RECEIPT_REQUIRED"]
    if source.get("kind")!="LIVE_INCUMBENT_TASK_LEDGER":
        reasons.append("V10_SOURCE_MUST_RECONCILE_WITH_CANON_V12")
    if excluded:reasons.append("SOURCE_STATUS_OR_REVIEW_HOLD")
    if not accept:reasons.append("ACCEPTANCE_CONTRACT_INCOMPLETE")
    deps=str(row.get("deps") or "")[:1200]
    card={
       "schema":CARD_SCHEMA,"original_task_id":tid,
       "source":{"kind":source.get("kind","HISTORICAL_GIT_V10_SOURCE_ONLY"),
                 "file":source["path"],
                 "record_index":line if source.get("kind")=="LIVE_INCUMBENT_TASK_LEDGER" else None,
                 "line":line if source.get("kind")!="LIVE_INCUMBENT_TASK_LEDGER" else None,
                 "record_sha256":evidence_hash,"repo_blob":source["blob"],
                 "document_sha256":source["sha256"],
                 "v12_canon_url":policy["canonical_v12"]},
       "priority":row.get("priority","UNKNOWN"),"source_status":state,
       "section":row.get("section"),"parent":row.get("parent"),
       "title":str(row.get("title",""))[:300],
       "goal":row["action"][:2500],"counterevidence":str(row.get("counter_check") or "")[:1200],
       "tests_and_acceptance":accept,"dependencies_text_data":deps,
       "specialty":specialty,"scope_text_data":str(row.get("scope") or "")[:1400],
       "creator":"NOX_GLOBAL_CARDFORGE_V12","source_text_is_data_only":True,
       "architect_phase":{"role":"MODEL-ARCHITECT-04",
           "review_of_real_code":"NOT_PERFORMED",
           "deliverables":["exact files and callsites","detailed root-cause analysis",
               "proposed improvement with baseline/quality goal",
               "test and rollback design","trace to acceptance criteria"],
           "code_writing_team":[
             {"service":"CODER-01","responsibility":"source and root cause","status":"NOT_ISSUED"},
             {"service":"CODER-02","responsibility":"minimal code and checks","status":"NOT_ISSUED"},
             {"service":"CODER-03","responsibility":"independent adversarial review","status":"NOT_ISSUED"}]},
       "quality_dimensions":ROLE_CRITERIA[specialty],
       "candidate_step0_state":"HOLD","ready":False,
       "model_inference_performed":False,"owner_lease":None,
       "native_started":False,"combank_accepted":False,
       "holds":reasons,
       "no_new_queue_created":True,
    }
    card["card_digest"]=objhash(card)
    return card,None

def page_real_cards(root,source,policy,limit=MAX_CARDS):
    """Materialize 12 real-source cards per tick. Versioned CARDS, not an execution queue."""
    outdir=root/"state/nox_global_card_proposals"
    marker=root/"state/nox_global_card_cursor.json"
    prior=optional_json(marker,65536) or {}
    source_id=source["sha256"]
    lines=source["raw"].splitlines()
    start=prior.get("next_line",0) if prior.get("source_sha256")==source_id else 0
    if type(start) is not int or start<0 or start>len(lines):start=0
    created=[];skips={};count=0;bad=0;seen=set()
    # Scan at most one full source pass; progress continues next tick.
    i=start;traversed=0
    while traversed<len(lines) and len(created)<limit:
        pos=i;i=(i+1)%max(1,len(lines));traversed+=1
        raw=lines[pos]
        if len(raw)>MAX_LINE:
            skips["SOURCE_ROW_TOO_LARGE"]=skips.get("SOURCE_ROW_TOO_LARGE",0)+1
            continue
        try:row=json.loads(raw)
        except (TypeError,ValueError):
            bad+=1;continue
        if type(row) is not dict:bad+=1;continue
        tid=row.get("id")
        if not isinstance(tid,str) or tid in seen:continue
        seen.add(tid)
        card,why=literal_task(row,pos+1,raw,source,policy)
        if why:
            skips[why]=skips.get(why,0)+1;continue
        filename=card["original_task_id"]+"."+card["card_digest"][:16]+".json"
        p=outdir/filename
        if p.exists():
            # A matching name is not proof of matching bytes.
            exists=optional_json(p,16384)
            if exists is None or exists.get("card_digest")!=card["card_digest"]:
                skips["PROPOSAL_HASH_CONFLICT"]=skips.get("PROPOSAL_HASH_CONFLICT",0)+1
            continue
        if not outdir.exists():outdir.mkdir(parents=True,exist_ok=True)
        try:
            # Write once: never overwrite a canonical card version or existing data.
            fd=os.open(str(p),os.O_CREAT|os.O_EXCL|os.O_WRONLY|getattr(os,"O_NOFOLLOW",0),0o600)
            with os.fdopen(fd,"w",encoding="utf-8") as f:
                json.dump(card,f,ensure_ascii=False,sort_keys=True,allow_nan=False)
                f.write("\n");f.flush();os.fsync(f.fileno())
            created.append({"task_id":tid,"source_line":pos+1,
                            "card_sha":card["card_digest"],"specialty":card["specialty"],
                            "ready":False})
        except (FileExistsError,OSError) as exc:
            skips["CANDIDATE_WRITE_HOLD_"+type(exc).__name__]=skips.get(
                "CANDIDATE_WRITE_HOLD_"+type(exc).__name__,0)+1
    # Cursor only indexes the original corpus; it is NOT a second task queue.
    atomic_json(marker,{"schema":"nox.global-cursor.v12","source_sha256":source_id,
                        "next_line":i,"total_source_lines":len(lines),
                        "updated_at_utc":iso()})
    return {"source_lines":len(lines),"next_source_line":i,
            "created_real_card_candidates":created,
            "created":len(created),"skipped":skips,"malformed_rows":bad,
            "cards_ready":0,"task_queue_writes":0,
            "status":"SOURCE_GROUNDED_PROPOSALS_ONLY"}

def resources(root):
    out={}
    try:
        fs=os.statvfs(root)
        free=fs.f_bavail*fs.f_frsize
        out["disk_free_gib"]=round(free/1024**3,3)
        out["disk_free_percent"]=round(100*fs.f_bavail/max(1,fs.f_blocks),2)
    except OSError:out["disk_state"]="HOLD_NO_DISK_METRIC"
    cgroup=Path("/sys/fs/cgroup")
    try:
        limit=(cgroup/"memory.max").read_text().strip()
        current=(cgroup/"memory.current").read_text().strip()
        if limit.isdigit() and current.isdigit() and int(limit)>0:
            out["cgroup_ram_headroom_pct"]=round(100*max(0,int(limit)-int(current))/int(limit),2)
        else:out["cgroup_ram_headroom_pct"]="UNKNOWN"
    except (OSError,ValueError):out["cgroup_ram_headroom_pct"]="UNKNOWN"
    try:
        proc=subprocess.run(["nvidia-smi","--query-gpu=utilization.gpu,memory.free,memory.total",
                         "--format=csv,noheader,nounits"],text=True,capture_output=True,
                         timeout=5,check=False)
        if proc.returncode==0:
            out["gpus"]=[]
            for row in proc.stdout.splitlines()[:8]:
                try:
                    used,free,total=[float(x.strip()) for x in row.split(",")]
                    if total>0 and 0<=free<=total and 0<=used<=100:
                        out["gpus"].append({"utilization_pct":used,
                                   "vram_free_pct":round(free/total*100,2)})
                except ValueError:continue
    except (OSError,subprocess.TimeoutExpired):pass
    return out

def models(root):
    topology=optional_json(root/"state/nox_topology.json") or {}
    entries=[]
    for role,info in (topology.get("advisors") or {}).items():
        if type(info) is not dict or info.get("status")!="up":continue
        url=info.get("url")
        name=info.get("model")
        if (type(url) is str and LOCAL.fullmatch(url) and
             type(name) is str and CODE_LLM.search(name) and not NON_GENERATIVE.search(name)):
            entries.append({"role":role,"model_id":name,
                           "url":url,"topology_reported_up":True,
                           "inference_post_verified":False})
    unique={}
    for entry in entries:unique[(entry["model_id"],entry["url"])]=entry
    return list(unique.values())[:40]

def blockers(resources,model_routes,queue,source_error):
    b=[]
    if source_error:b.append(source_error)
    free=resources.get("disk_free_gib")
    pct=resources.get("disk_free_percent")
    if not isinstance(free,(float,int)) or not isinstance(pct,(float,int)):
        b.append("DISK_TELEMETRY_UNVERIFIED")
    elif free<5 or pct<10:b.append("DISK_BELOW_OPERATIONAL_RESERVE")
    ram=resources.get("cgroup_ram_headroom_pct")
    if not isinstance(ram,(float,int)) or ram<15:b.append("CGROUP_RAM_RESERVE_UNVERIFIED_OR_LOW")
    gpu=resources.get("gpus")
    if not gpu:b.append("GPU_TELEMETRY_UNVERIFIED")
    elif any(x["utilization_pct"]>=90 for x in gpu):b.append("GPU_TARGET_90PCT_REACHED")
    elif any(x["vram_free_pct"]<10 for x in gpu):b.append("VRAM_RESERVE_LOW")
    if not model_routes:b.append("NO_VERIFIED_CODING_MODEL_ROUTE")
    if any(x["state"]!="OBSERVED_ONLY" for x in queue["incumbent_files"]):
        b.append("INCUMBENT_QUEUE_SOURCE_UNVERIFIED")
    b.extend(["S03_NATIVE_GLOBAL_PORT_NOT_BOUND","STEP0_NATIVE_RECEIPT_UNVERIFIED",
              "OWNER_CAS_15_NOT_ATTESTED","SHARED_CASCADE_V4_GPU_LEASE_UNVERIFIED",
              "COMBANK_NATIVE_ACCEPTANCE_NOT_ATTESTED"])
    return b

def tick(root):
    root=Path(root)
    policy=cfg(root)
    src,error=preferred_source(root)
    queue=queue_observation(root)
    hardware=resources(root)
    routes=models(root)
    cards={"status":"HOLD_SOURCE","created":0,"cards_ready":0}
    if src is not None:
        cards=page_real_cards(root,src,policy,MAX_CARDS)
    issues=blockers(hardware,routes,queue,error)
    report={
       "schema":SCHEMA,"observed_at_utc":iso(),
       "global_supercontext_state":"OBSERVATORY_ACTIVE_S03_BINDING_UNVERIFIED",
       "architecture":"S03_LONG + EXISTING_OWNER_WORKING + TASKPACKET_TASK",
       "actual_S03_content_accessed":False,
       "memory_copies_created":0,
       "self_model":{"status":"INSTRUMENTED_OPERATIONAL_SELF_ASSESSMENT",
                     "not_human_consciousness_claim":True,
                     "known_blocker_count":len(issues),
                     "unknown_native_dispatch":True},
       "roles":{"AUTO_CODE":4,"AUTO_DESIGN":3,"AUTO_UI":4,"AUTO_WEB":4,
                "dedicated_coders":3,"architect_reviewers":1},
       "source":{"path":src["path"],"kind":src.get("kind"),"git_blob":src["blob"],
                 "sha256":src["sha256"],"records_in_original":src.get("original_records")} if src is not None else {"status":error},
       "candidate_cards":cards,"incumbent_queue":queue,
       "resources":hardware,"topology_code_models":routes,
       "blockers":issues,
       "physical_15_running":"UNVERIFIED",
       "native_owner_claims":0,
       "accepted_by_combank":"UNVERIFIED",
       "code_patches_applied":0,
       "model_calls_issued":0,
       "training_started":False,
       "no_competing_queue_created":True,
       "next_action":"NATIVE_OWNER_S03_STEP0_CAS_COMBANK_BOUNDARY",
    }
    atomic_json(root/"control_reports/nox_global_ops_v12_runtime.json",report)
    return report

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--root",default="/workspace/nox")
    parser.add_argument("--once",action="store_true")
    parser.add_argument("--serve",action="store_true")
    parser.add_argument("--interval",type=int,default=90)
    args=parser.parse_args()
    if not (args.once or args.serve):parser.error("--once or --serve required")
    root=Path(args.root)
    if not (root/"state").is_dir() or not (root/"control_repo/.git").is_dir():
        raise SystemExit("HOLD_ROOT_NOT_VERIFIED")
    if args.once:
        x=tick(root)
        print(json.dumps({"state":x["global_supercontext_state"],
             "new_real_candidates":x["candidate_cards"]["created"],
             "blockers":x["blockers"],"native_15":"UNVERIFIED"},ensure_ascii=False))
        return
    if not 45<=args.interval<=3600:parser.error("--interval must be 45..3600 seconds")
    lock_path=root/"state/nox_global_ops_v12.lock"
    with lock_path.open("a+") as lock:
        try:fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise SystemExit("HOLD_OTHER_GLOBAL_OPS_RUNNING")
        while True:
            try:
                x=tick(root)
                print(json.dumps({"heartbeat":x["observed_at_utc"],
                     "new_source_cards":x["candidate_cards"]["created"],
                     "blockers":x["blockers"][:12],"native_15":"UNVERIFIED"},
                     ensure_ascii=False),flush=True)
            except Exception as exc:
                print(json.dumps({"heartbeat":iso(),"state":"HOLD_OBSERVER_ERROR",
                      "reason":type(exc).__name__},ensure_ascii=False),flush=True)
            time.sleep(args.interval)
if __name__=="__main__":main()
