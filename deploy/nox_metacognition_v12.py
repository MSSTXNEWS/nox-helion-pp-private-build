#!/usr/bin/env python3
"""NOX v12 — global metacognitive control plane (24/7, fail-closed).

Functional awareness, NOT a claim of subjective consciousness.
This is the single read-only derived SelfState for chat, strategy, architect
and workers. It references authoritative S03/owner/TaskPacket sources; it never
creates a second queue or a new persistent memory store, never fabricates
accepted work, never executes AI text, never bypasses STOP/CAS/COMBANK.
A trusted native owner and authorized S03 port must be bound by their existing
owners before memory contents are retrieved or TaskIDs are executed.

The always-on loop observes: state → uncertainty → risk → next admissible
investigation. Heavy inference is event-driven and guarded elsewhere.
"""
from __future__ import annotations

import argparse
import datetime as dt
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

SCHEMA="nox.metacognition.global.v12"
VIEW_SCHEMA="nox.selfview.operational.v12"
MAX_JSON=262144
MAX_AGE=180
INTERVAL_MIN=30
INTERVAL_MAX=3600
SAFE_STATUS=re.compile(r"^[A-Z][A-Z0-9_]{0,80}$")
SERVICES=("nox_control_poll","nox_selfwork","nox_dispatch_brain",
          "nox_coder30b","nox_cascade","nox_channels","nox_global_ops_v12")
BLOCKER_CATALOG={
 "DISK_BELOW_RESERVE":{"severity":"P0","repair":"PROVENANCE_GATED_CACHE_PRUNE",
  "needs":"verified origin and ownership of disposable bytes; no model/data deletion"},
 "RAM_HEADROOM_LOW":{"severity":"P0","repair":"WORKLOAD_CONCURRENCY_AND_KV_REBALANCE",
  "needs":"current cgroup headroom, model profiles and peak memory"},
 "GPU_TARGET_REACHED":{"severity":"P1","repair":"FAIR_YIELD_CHECKPOINT",
  "needs":"owner GPU budget and active chat/lease evidence"},
 "GPU_METRICS_UNKNOWN":{"severity":"P0","repair":"RESTORE_GPU_TELEMETRY",
  "needs":"read-only nvidia-smi and verified device ownership"},
 "OWNER_NATIVE_UNBOUND":{"severity":"P0","repair":"BIND_INCUMBENT_OWNER_CAS",
  "needs":"trusted native owner callsite; STOP epoch/fence/revision proof"},
 "CASCADE_GPU_LEASE_SPLIT":{"severity":"P0","repair":"UNIFY_CASCADE_AND_V4_GPU_OWNER",
  "needs":"exact lease protocol under incumbent resource owner"},
 "STEP0_RECEIPTS_MISSING":{"severity":"P0","repair":"ISSUE_SOURCE_GROUNDED_STEP0",
  "needs":"source version, dependency closure, scope, acceptance and reviewer"},
 "COMBANK_NATIVE_UNVERIFIED":{"severity":"P0","repair":"BIND_INDEPENDENT_ACCEPTANCE",
  "needs":"actual accepted TaskID/revision/artifact digest/readback"},
 "S03_AUTHORITATIVE_UNBOUND":{"severity":"P0","repair":"BIND_S03_ACL_VERSIONED_PORT",
  "needs":"authorized S03Port, revocation, project scope and epoch"},
 "LIVE_SELFWORK_RELEASE_CONFLICT":{"severity":"P0","repair":"THREE_WAY_SOURCE_MERGE",
  "needs":"live hash, base commit, separate diff, rollback and one dispatcher"},
 "MODEL_POST_UNVERIFIED":{"severity":"P1","repair":"SMALL_REAL_POST_SMOKE_AFTER_RESOURCE_GATE",
  "needs":"resident model ID / exact route + authorized inference permit"},
 "CANON_SOURCE_UNKNOWN":{"severity":"P0","repair":"RESOLVE_LIVE_UNIFIED_TASKS_SCHEMA",
  "needs":"original TaskID, revision and reliable state mapping"},
}
BUDGET={"cpu_max_pct":90.0,"gpu_max_pct":90.0,
        "disk_min_pct_for_heavy":10.0,"ram_headroom_min_pct":15.0}
ROLES={"CODE":4,"DESIGN":3,"UI":4,"WEB":4}
_CLOSED={"COMPLETED","ACCEPTED","VERIFIED_DONE"}

def utc():
 return dt.datetime.now(dt.timezone.utc).isoformat()

def atomic(path,data):
 path.parent.mkdir(parents=True,exist_ok=True)
 fd,tmp=tempfile.mkstemp(prefix=".nox-awareness-",dir=str(path.parent))
 try:
  with os.fdopen(fd,"w",encoding="utf-8") as file:
   json.dump(data,file,ensure_ascii=False,sort_keys=True,allow_nan=False)
   file.write("\n");file.flush();os.fsync(file.fileno())
  os.chmod(tmp,0o600);os.replace(tmp,path)
 finally:
  if os.path.exists(tmp):os.unlink(tmp)

def secure_json(path,maxbytes=MAX_JSON):
 try:
  fd=os.open(str(path),os.O_RDONLY|os.O_NONBLOCK|getattr(os,"O_NOFOLLOW",0))
  with os.fdopen(fd,"rb") as file:
   st=os.fstat(file.fileno())
   if not stat.S_ISREG(st.st_mode) or st.st_size>maxbytes:raise ValueError("FILE_UNTRUSTED")
   raw=file.read(maxbytes+1)
  if len(raw)>maxbytes:raise ValueError("FILE_TOO_LARGE")
  data=json.loads(raw)
  if type(data) is not dict:raise ValueError("DOCUMENT_SCHEMA")
  age=max(0,time.time()-st.st_mtime)
  return data,age
 except (OSError,ValueError,TypeError):
  return None,None

def witness(root,rel,schema,ttl=MAX_AGE):
 doc,age=secure_json(root/rel)
 if doc is None or doc.get("schema")!=schema:
  return {"state":"UNKNOWN","age_seconds":None,"data":None}
 if age>ttl:
  return {"state":"STALE","age_seconds":round(age,1),"data":None}
 return {"state":"RECENT","age_seconds":round(age,1),"data":doc}

def metrics(root):
 d={"observed_at_utc":utc(),"disk":{},"ram":{},"gpus":[],
    "cpu":{"state":"UNKNOWN"},"resource_sampled":False}
 try:
  v=os.statvfs(root)
  d["disk"]={"state":"OBSERVED",
     "free_gib":round(v.f_bavail*v.f_frsize/1024**3,3),
     "free_pct":round(v.f_bavail/max(1,v.f_blocks)*100,2)}
 except OSError:d["disk"]={"state":"UNKNOWN"}
 try:
  c=Path("/sys/fs/cgroup")
  limit=(c/"memory.max").read_text().strip()
  used=(c/"memory.current").read_text().strip()
  if limit.isdecimal() and used.isdecimal() and int(limit)>0:
   d["ram"]={"state":"OBSERVED","limit_gib":round(int(limit)/1024**3,2),
             "free_gib":round(max(0,int(limit)-int(used))/1024**3,2),
             "headroom_pct":round(max(0,int(limit)-int(used))/int(limit)*100,2)}
  else:d["ram"]={"state":"UNKNOWN"}
 except (OSError,ValueError):d["ram"]={"state":"UNKNOWN"}
 try:
  p=subprocess.run(["nvidia-smi","--query-gpu=utilization.gpu,memory.free,memory.total",
                  "--format=csv,noheader,nounits"],
      text=True,capture_output=True,timeout=4,check=False)
  if p.returncode==0:
   for line in p.stdout.splitlines()[:8]:
    try:
     util,free,total=[float(x.strip()) for x in line.split(",")]
     if 0<=util<=100 and 0<=free<=total and total>0:
      d["gpus"].append({"utilization_pct":round(util,1),
         "vram_headroom_pct":round(free/total*100,2)})
    except ValueError:continue
 except (OSError,subprocess.TimeoutExpired):pass
 # CPU current utilization is not guessed from load average or number of cores.
 # An optional independent native broker can add a measured CPU time series.
 d["resource_sampled"]=bool(d["disk"].get("state")=="OBSERVED" and
                               d["ram"].get("state")=="OBSERVED" and d["gpus"])
 return d

def supervisors():
 try:
  r=subprocess.run(["supervisorctl","status"],text=True,capture_output=True,
                   timeout=6,check=False)
  if r.returncode:raise ValueError("SUPERVISOR_UNAVAILABLE")
  lines=r.stdout.splitlines()[:500]
  data={}
  for line in lines:
   bits=line.split()
   if len(bits)>=2 and bits[0] in SERVICES:
    data[bits[0]]=bits[1].upper()
  for name in SERVICES:data.setdefault(name,"UNOBSERVED")
  return {"state":"OBSERVED","services":data,
          "reported_services":len(lines)}
 except (OSError,ValueError,subprocess.TimeoutExpired):
  return {"state":"UNKNOWN","services":{name:"UNOBSERVED" for name in SERVICES}}

def gather(root):
 return {
  "global_cards":witness(root,"control_reports/nox_global_ops_v12_runtime.json",
                         "nox.global-operations.v12",ttl=220),
  "source_install":witness(root,"control_reports/nox_global_ops_517.json",
                           "nox.k1.global-24x7.install.v12",ttl=3600),
  "auto15_install":witness(root,"control_reports/nox_selfwork15_516.json",
                           "nox.k1.selfwork15.install.v12",ttl=3600),
  "owner_lease":witness(root,"control_reports/nox_v12_auto15_native_514.json",
                        "nox.k1.15auto.megapatch.v1",ttl=180),
  "s03":witness(root,"control_reports/nox_s03_native_port_receipt_v12.json",
                        "nox.s03.native.port-receipt.v12",ttl=180),
  "step0":witness(root,"control_reports/nox_step0_native_receipt_v12.json",
                          "nox.step0.native.receipt.v12",ttl=180),
  "combank":witness(root,"control_reports/nox_combank_native_receipt_v12.json",
                           "nox.combank.native-receipt.v12",ttl=180),
 }

def status_if(w,key,expect):
 if w["state"]!="RECENT":return False
 data=w["data"]
 return data.get(key)==expect

def evaluate(root,sources,hardware,processes):
 b=[]
 def add(code):
  if code not in b:b.append(code)
 disk=hardware["disk"]
 if disk.get("state")!="OBSERVED" or disk["free_gib"]<5 or disk["free_pct"]<10:
  add("DISK_BELOW_RESERVE")
 ram=hardware["ram"]
 if ram.get("state")!="OBSERVED" or ram["headroom_pct"]<15:
  add("RAM_HEADROOM_LOW")
 if not hardware["gpus"]:
  add("GPU_METRICS_UNKNOWN")
 elif any(x["utilization_pct"]>=90 for x in hardware["gpus"]):
  add("GPU_TARGET_REACHED")
 if not status_if(sources["owner_lease"],"state","OWNER_LEASES_OBSERVED"):
  add("OWNER_NATIVE_UNBOUND")
 if not status_if(sources["step0"],"native_receipt_verified",True):
  add("STEP0_RECEIPTS_MISSING")
 if not status_if(sources["s03"],"native_acl_epoch_verified",True):
  add("S03_AUTHORITATIVE_UNBOUND")
 if not status_if(sources["combank"],"independent_acceptance_verified",True):
  add("COMBANK_NATIVE_UNVERIFIED")
 # There are two independent legacy GPU lease mechanisms; their unification
 # requires an authoritative real owner receipt, not just a config string.
 if not status_if(sources["owner_lease"],"shared_cascade_v4_gpu_lease_verified",True):
  add("CASCADE_GPU_LEASE_SPLIT")
 inst=sources["auto15_install"]
 if (inst["state"]=="RECENT" and inst["data"].get("reason") in
     ("UNRECOGNIZED_LIVE_SELF_WORK_CODE","UNRECOGNIZED_LIVE_SELF_WORK_CODE")):
  add("LIVE_SELFWORK_RELEASE_CONFLICT")
 if sources["global_cards"]["state"]!="RECENT":
  add("CANON_SOURCE_UNKNOWN")
 else:
  d=sources["global_cards"]["data"]
  src=d.get("source") or {}
  if (not isinstance(src,dict) or src.get("status") or
      src.get("kind") not in ("LIVE_INCUMBENT_TASK_LEDGER","HISTORICAL_GIT_V10_SOURCE_ONLY")):
   add("CANON_SOURCE_UNKNOWN")
 if (processes["state"]!="OBSERVED" or
     processes["services"].get("nox_coder30b")!="RUNNING"):
  add("MODEL_POST_UNVERIFIED")
 else:
  # RUNNING is not model POST evidence; still unknown.
  add("MODEL_POST_UNVERIFIED")
 return b

def age_to_string(age):
 return "UNKNOWN" if age is None else str(int(age))

def read_prev(root):
 old,age=secure_json(root/"control_reports/nox_metacognition_v12.json")
 if old and old.get("schema")==SCHEMA and age is not None and age<24*3600:
  return old
 return None

def assess(root):
 root=Path(root)
 sources=gather(root)
 hardware=metrics(root)
 processes=supervisors()
 blocks=evaluate(root,sources,hardware,processes)
 previous=read_prev(root)
 old=set(previous.get("current_blockers",[])) if previous else set()
 gained=sorted(set(blocks)-old)
 disappeared=sorted(old-set(blocks))
 # A disappearance does NOT mean fixed unless native pre/post evidence proves it.
 previous_last=previous.get("observed_at_utc") if previous else None
 global_report=sources["global_cards"]["data"] if sources["global_cards"]["state"]=="RECENT" else {}
 models=global_report.get("topology_code_models",[])
 seen_ids=(global_report.get("incumbent_queue") or {}).get("distinct_task_ids_observed")
 card_count=(global_report.get("candidate_cards") or {}).get("created",0)
 if not isinstance(card_count,int):card_count=0
 evidence=[{"code":code,"severity":BLOCKER_CATALOG[code]["severity"],
           "source":"OBSERVED_OR_MISSING_ATTESTATION",
           "recommended_action":BLOCKER_CATALOG[code]["repair"],
           "requires":BLOCKER_CATALOG[code]["needs"],
           "state":"OPEN_OR_UNVERIFIED","silently_cleared":False}
          for code in sorted(blocks,key=lambda x:(BLOCKER_CATALOG[x]["severity"],x))]
 deficit=sum(1 for x in sources.values() if x["state"]!="RECENT")
 selfview={
  "schema":VIEW_SCHEMA,"observed_at_utc":utc(),"expires_in_seconds":180,
  "operational_state":"ATTENTION_REQUIRED" if blocks else "OBSERVED_ONLY",
  "source_reliability":"BOUNDED_NATIVE_OBSERVATION_WITH_UNVERIFIED_PORTS",
  "subjective_consciousness_claimed":False,
  "identity":"NOX_HELION_SAME_CANONICAL_SYSTEM_NOT_NEW_PERSONA",
  "global_memory":{"LONG":"AUTHORITATIVE_S03_ONLY","WORKING":"INCUMBENT_OWNER_EVENTS",
                   "TASK":"INCUMBENT_TASKPACKET","memory_db_created":False,
                   "s03_acl_port":"NOT_ATTESTED" if "S03_AUTHORITATIVE_UNBOUND" in blocks else "RECENT_RECEIPT_ONLY"},
  "resources":{"cpu_utilization_pct":"UNKNOWN", "cpu_target_pct":90,
               "gpu_target_pct":90,
               "disk_free_pct":hardware["disk"].get("free_pct"),
               "ram_headroom_pct":hardware["ram"].get("headroom_pct"),
               "gpus":hardware["gpus"]},
  "queue":{"observed_distinct_ids":seen_ids,
           "last_new_source_candidates":card_count,
           "ready_native_count":"NOT_ATTESTED"},
  "coder_services":["CODER-01","CODER-02","CODER-03"],
  "architect":"MODEL-ARCHITECT-04",
  "auto_roster":{"CODE":4,"DESIGN":3,"UI":4,"WEB":4,
                 "configured":15,"native_running":"UNVERIFIED"},
  "attention":{"known_open_blockers":len(blocks),"evidence_stale_or_missing":deficit,
       "newly_observed":gained,"no_longer_observed":disappeared,
       "closed_by_verified_fix":[],
       "next_critical_action":evidence[0]["recommended_action"] if evidence else "KEEP_OBSERVING",
       "evidence_gap":"NO_VERIFIED_OWNER_STEP0_COMBANK_CHAIN"},
  "processing":{"new_queue_created":False,"no_inference_running_claim":True,
       "training_started":False,"accepted_work":"UNVERIFIED"},
 }
 report={
  "schema":SCHEMA,"observed_at_utc":selfview["observed_at_utc"],
  "previous_observation_utc":previous_last,
  "global_selfview":selfview,
  "evidence_timestamps":{k:{"state":v["state"],"age_seconds":v["age_seconds"]}
                         for k,v in sources.items()},
  "hardware":hardware,"supervisor":processes,
  "current_blockers":blocks,"repair_candidates":evidence,
  "newly_observed_blockers":gained,"no_longer_observed_blockers":disappeared,
  "closure_requires_independent_receipt":True,
  "closed_incidents_count":0,
  "model_inference_performed":False,"native_task_claims_made":0,
  "s03_reads_unrestricted":False,"new_memory_stores":0,
  "task_queue_writes":0,"code_changes_applied":0,
  "next_owner_step":"BIND_NATIVE_S03_OWNER_AND_COMBANK_THEN_FIRST_REAL_TASK",
 }
 return report

def once(root):
 report=assess(root)
 root=Path(root)
 atomic(root/"control_reports/nox_metacognition_v12.json",report)
 # This is a bounded *derived observation cache*, NOT a second S03 long memory.
 atomic(root/"state/nox_global_derived_self_view_v12.json",report["global_selfview"])
 return {"schema":SCHEMA,"observed_at_utc":report["observed_at_utc"],
         "blockers":len(report["current_blockers"]),
         "native_15":"UNVERIFIED","memory_db_created":False}

def main(argv=None):
 a=argparse.ArgumentParser()
 a.add_argument("--root",default="/workspace/nox")
 a.add_argument("--once",action="store_true")
 a.add_argument("--serve",action="store_true")
 a.add_argument("--interval",type=int,default=60)
 opts=a.parse_args(argv)
 if not (opts.once or opts.serve):a.error("--once or --serve required")
 root=Path(opts.root)
 if not (root/"state").is_dir() or not (root/"control_reports").is_dir():
  raise SystemExit("HOLD_K1_ROOT_UNVERIFIED")
 if opts.once:
  print(json.dumps(once(root),sort_keys=True));return
 if not INTERVAL_MIN<=opts.interval<=INTERVAL_MAX:a.error("interval must be 30..3600")
 stopped=[False]
 def stop(*_):stopped[0]=True
 signal.signal(signal.SIGTERM,stop)
 signal.signal(signal.SIGINT,stop)
 lock=root/"state/nox_metacognition_v12.lock"
 with lock.open("a+") as f:
  try:fcntl.flock(f.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BlockingIOError:raise SystemExit("HOLD_ALREADY_RUNNING")
  while not stopped[0]:
   try:print(json.dumps(once(root),sort_keys=True),flush=True)
   except Exception as e:
    print(json.dumps({"schema":SCHEMA,"state":"HOLD_OBSERVER_FAILURE",
                      "reason":type(e).__name__,"observed_at_utc":utc()},
                     sort_keys=True),flush=True)
   # Check for a termination signal while sleeping; no new model tokens.
   for _ in range(opts.interval):
    if stopped[0]:break
    time.sleep(1)
if __name__=="__main__":main()
