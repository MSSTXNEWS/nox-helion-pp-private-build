#!/usr/bin/env python3
"""NOX AUTONOMIC V12: three independent CPU finite-state microcontrollers.

A/B/C mutually observe and, when safe, restore each other and declared NOX
housekeeping services. Three independent observations + two independent votes
+ a *single* global action lock give bounded double-control. The surviving
third controller can START a stopped peer when a second controller is lost.
Supervisor (started by the host) remains an independent fourth recovery layer.

Meaningful checks: Supervisor state PLUS heartbeat/schema/freshness or local
HTTP response. RUNNING/200 never equals semantic task acceptance; model tokens,
Step0 and COMBANK require independent native evidence. Those protected systems
are observed but NOT restarted or claimed without their trusted native owner.
No shell=True, no external HTTP, no downloads, no model copies or deletion.
"""
from __future__ import annotations
import argparse
import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import stat
import subprocess
import tempfile
import time
import urllib.error
import urllib.request

SCHEMA="nox.autonomic.cpu-micro.v12"
ROLE_NAMES={"A":"nox_autonomic_a_v12",
            "B":"nox_autonomic_b_v12",
            "C":"nox_autonomic_c_v12"}
MAX_BYTES=262144
MAX_ACTIONS=4
MIN_TICK=25
MAX_TICK=240
SAFE_STALE_RESTART=frozenset(("nox_metacognition_v12",))
NO_RESTART=("nox_dispatch_brain","nox_selfwork","nox_selfwork_auto15",
            "nox_gpu_owner_v1","nox_coder30b","nox_cascade","nox_judges",
            "nox_cards15_review_v1")
STATES={"RUNNING","STOPPED","EXITED","FATAL","BACKOFF","STARTING","UNKNOWN"}
STOPPED={"STOPPED","EXITED","FATAL","BACKOFF"}
RECO=re.compile(r"^[A-Za-z0-9_.-]{1,90}$")
ACCEPTANCE_REQUIRES="NATIVE_TASKID_REVISION_RUN_FENCE_ARTIFACT_REVIEW_AND_COMBANK_READBACK"

def utc():
 return datetime.datetime.now(datetime.timezone.utc).isoformat()

def read_regular(path,limit=MAX_BYTES):
 try:
  fd=os.open(str(path),os.O_RDONLY|os.O_NONBLOCK|getattr(os,"O_NOFOLLOW",0))
  with os.fdopen(fd,"rb") as f:
   st=os.fstat(f.fileno())
   if not stat.S_ISREG(st.st_mode) or st.st_size>limit: return None,None
   payload=f.read(limit+1)
  if len(payload)>limit:return None,None
  return payload,st
 except OSError:return None,None

def read_json(path,limit=MAX_BYTES):
 data,st=read_regular(path,limit)
 if data is None:return None,None
 try:
  value=json.loads(data)
  return (value if type(value) is dict else None),st
 except (ValueError,TypeError,UnicodeDecodeError):
  return None,None

def atomic(path,value):
 path.parent.mkdir(parents=True,exist_ok=True)
 fd,tmp=tempfile.mkstemp(prefix=".nox-autonomic-",dir=str(path.parent))
 try:
  with os.fdopen(fd,"w",encoding="utf-8") as f:
   json.dump(value,f,sort_keys=True,ensure_ascii=False,allow_nan=False)
   f.write("\n");f.flush();os.fsync(f.fileno())
  os.chmod(tmp,0o600);os.replace(tmp,path)
 finally:
  if os.path.exists(tmp):os.unlink(tmp)

def sup(*args,timeout=7):
 if not args or args[0] not in ("status","start","restart"):raise ValueError("SUPERVISOR_COMMAND")
 try:
  return subprocess.run(["supervisorctl",*args],capture_output=True,text=True,
          timeout=timeout,check=False)
 except (OSError,subprocess.TimeoutExpired):
  return None

def all_status():
 x=sup("status",timeout=8)
 if x is None or x.returncode:return None
 out={}
 for line in x.stdout.splitlines()[:700]:
  bits=line.split()
  if len(bits)>=2 and RECO.fullmatch(bits[0]) and bits[1] in STATES:
   out[bits[0]]=bits[1]
 return out

def local_http(url):
 from urllib.parse import urlparse
 parsed=urlparse(url)
 if parsed.scheme!="http" or parsed.hostname not in ("127.0.0.1","localhost"):
  return "REJECTED_NONLOCAL"
 if not parsed.port or parsed.username or parsed.password or parsed.fragment:
  return "REJECTED_URL"
 if parsed.path not in ("/v1/models","/canon/queue","/health","/api/health"):
  return "REJECTED_PATH"
 class NoRedirect(urllib.request.HTTPRedirectHandler):
  def redirect_request(self,req,fp,code,msg,headers,newurl):
   raise urllib.error.HTTPError(req.full_url,code,"REDIRECT_BLOCKED",headers,fp)
 opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),
                                    NoRedirect())
 try:
  req=urllib.request.Request(url,method="GET")
  with opener.open(req,timeout=3) as resp:
   if resp.status!=200:return "FUNCTION_UNKNOWN"
   raw=resp.read(32769)
  if len(raw)>32768:return "FUNCTION_UNKNOWN"
  v=json.loads(raw)
  if not isinstance(v,dict):return "FUNCTION_UNKNOWN"
  if parsed.path=="/v1/models":
   rows=v.get("data")
   return "MODEL_REGISTRY_ONLY_NOT_GENERATION" if isinstance(rows,list) and any(
     isinstance(e,dict) and e.get("id") for e in rows) else "FUNCTION_UNKNOWN"
  if parsed.path=="/canon/queue":
   return "QUEUE_ENDPOINT_ONLY_NOT_CAS" if any(k in v for k in ("status","state","active","counts","agents","worker_slots")) else "FUNCTION_UNKNOWN"
  if "ok" in v and v["ok"] is False:return "FUNCTION_FAILED"
  return "HEALTH_JSON_ONLY_NOT_TASK_RESULT"
 except (OSError,ValueError,TypeError,urllib.error.URLError):
  return "FUNCTION_UNKNOWN"

def function_probe(root,record):
 p=record.get("health")
 if not isinstance(p,dict):return "FUNCTION_UNKNOWN"
 kind=p.get("kind")
 if kind=="native_receipt_required":return "NATIVE_E2E_UNVERIFIED"
 if kind in ("heartbeat","json","owner_task_progress"):
  rel=p.get("path")
  if not isinstance(rel,str) or not rel.startswith("/") and (
       ".." in Path(rel).parts or rel.startswith("~")):
   return "INVALID_CHECK_PATH"
  file=Path(rel) if rel.startswith("/") else root/rel
  if kind=="heartbeat":
   raw,st=read_regular(file,32768)
   if raw is None:return "FUNCTION_UNKNOWN"
   age=time.time()-st.st_mtime
   return "RECENT_HEARTBEAT_NOT_EFFECT" if 0<=age<=p.get("max_age_s",150) else "STALE_FUNCTION"
  doc,st=read_json(file)
  if doc is None or st is None:return "FUNCTION_UNKNOWN"
  if kind=="json" and p.get("schema") and doc.get("schema")!=p.get("schema"):
   return "FUNCTION_SCHEMA_MISMATCH"
  age=time.time()-st.st_mtime
  if not 0<=age<=p.get("max_age_s",240):return "STALE_FUNCTION"
  if kind=="owner_task_progress":
   return "PROCESS_LOCAL_ONLY_NOT_COMBANK"
  return "RECENT_STRUCTURED_OBSERVATION"
 if kind in ("localhost_model_registry","localhost_json"):
  url=p.get("url")
  if not isinstance(url,str):return "INVALID_URL"
  return local_http(url)
 return "FUNCTION_UNKNOWN"

def policy(root):
 file=root/"control_repo/deploy/nox_autonomic_full_boot_v12.json"
 d,st=read_json(file,131072)
 if not d or d.get("schema")!="nox.autonomic.full-boot.v12":raise ValueError("MANIFEST_UNKNOWN")
 services=d.get("services")
 if type(services) is not list or len(services)<10 or len(services)>80:
  raise ValueError("MANIFEST_SERVICE_COUNT")
 names=[x.get("name") for x in services if isinstance(x,dict)]
 if len(names)!=len(services) or len(set(names))!=len(names) or not all(
    isinstance(x,str) and RECO.fullmatch(x) for x in names):
  raise ValueError("MANIFEST_SERVICE_NAMES")
 if set(ROLE_NAMES.values())-set(names):raise ValueError("PEER_SERVICES_MISSING")
 if d.get("safety",{}).get("never_modify") is None:raise ValueError("MISSING_SAFETY")
 return d

def votes_dir(root):
 return root/"state/nox_autonomic"

def vote_path(root,role):
 return votes_dir(root)/(role+".vote.json")

def state_path(root,role):
 return votes_dir(root)/(role+".counter.json")

def load_counters(root,role):
 x,_=read_json(state_path(root,role),32768)
 if not x or x.get("schema")!=SCHEMA or x.get("role")!=role:return {}
 r=x.get("counts")
 if not isinstance(r,dict):return {}
 return {k:int(v) for k,v in r.items() if isinstance(k,str) and
         isinstance(v,int) and 0<=v<=1000}

def structural_status(root,manifest,raw,role):
 roster=manifest["services"]
 previous=load_counters(root,role)
 counts={};observations={}
 for record in roster:
  name=record["name"]
  st=raw.get(name,"UNKNOWN") if raw else "UNKNOWN"
  if st not in STATES:st="UNKNOWN"
  fn=function_probe(root,record) if st=="RUNNING" else "NOT_RUNNING"
  # A heartbeat failure is meaningful, but not proof that rebooting a
  # running task or model is safe. Such services receive repair proposals.
  failed=(st in STOPPED or
          (st=="RUNNING" and fn in ("STALE_FUNCTION","FUNCTION_FAILED",
                                    "FUNCTION_SCHEMA_MISMATCH")))
  n=min(1000,previous.get(name,0)+1) if failed else 0
  counts[name]=n
  observations[name]={"supervisor":st,"functional":fn,"failed_count":n,
    "eligible_to_consider":n>=3,
    "live_model_generation_attested":False,
    "native_combank_acceptance_attested":False}
 return observations,counts

def active_stop_unknown(root):
 # The observer never assumes a missing STOP flag means STOP inactive.
 # Keep passive care services running. Production workers need native
 # owner approval to restart; the manifest disables auto recovery for them.
 return True

def record_votes(root,role,observations,manifest):
 # All three observe all organs; votes are for restricted supervisor actions
 # only. A peer service can be started by one surviving observer, others
 # need two independent recent votes on the same down-state.
 active={}
 for r in manifest["services"]:
  name=r["name"];x=observations[name]
  if x["failed_count"]<3:continue
  if x["supervisor"] in STOPPED:
   action="START_STOPPED"
  elif x["supervisor"]=="RUNNING" and x["functional"] in (
          "STALE_FUNCTION","FUNCTION_FAILED","FUNCTION_SCHEMA_MISMATCH"):
   action="RESTART_STALE_RUNNING"
  else:continue
  if not r.get("automatic_start") and name not in ROLE_NAMES.values():
   action="HOLD_OWNER_OR_RESOURCE_APPROVAL"
  active[name]={"action":action,"supervisor":x["supervisor"],
   "functional":x["functional"],"role":role}
 vote={"schema":SCHEMA,"role":role,"observed_at_epoch":time.time(),
       "expires_after_s":145,"suggestions":active,
       "notes":"DIAGNOSTIC_VOTES_NOT_NATIVE_TASK_PERMISSIONS"}
 atomic(vote_path(root,role),vote)

def read_quorum(root,name,proposal,*,single_peer_recovery=False):
 confirmations=[]
 now=time.time()
 for role in ROLE_NAMES:
  doc,st=read_json(vote_path(root,role),131072)
  if not doc or doc.get("schema")!=SCHEMA or doc.get("role")!=role:continue
  age=now-doc.get("observed_at_epoch",0)
  if type(age) not in (int,float) or not 0<=age<=145:continue
  candidate=(doc.get("suggestions") or {}).get(name)
  if not isinstance(candidate,dict):continue
  if (candidate.get("action")==proposal["action"] and
      candidate.get("supervisor")==proposal["supervisor"] and
      (proposal["action"]!="RESTART_STALE_RUNNING" or
       candidate.get("functional")==proposal.get("functional"))):
   confirmations.append(role)
 return len(confirmations)>=2 or (single_peer_recovery and len(confirmations)>=1)

def allowed_recovery(record,proposal,live_state,manifest):
 name=record["name"]
 if name in NO_RESTART:return False,"PROTECTED_NATIVE_OWNER"
 if name in manifest["safety"].get("never_auto_restart",[]):
  return False,"PROTECTED_POLICY"
 if not record.get("automatic_start"):
  return False,"NOT_IN_AUTONOMOUS_REPAIR_ALLOWLIST"
 if live_state=="RUNNING" and proposal["action"]=="RESTART_STALE_RUNNING":
  # Only an isolated *read-only* self-state observer can be restarted while
  # RUNNING, after 2 votes, repeated failures, an action lock and cooldown.
  if name in SAFE_STALE_RESTART and record.get("group") in ("G1","G2"):
   return True,"SAFE_READ_ONLY_OBSERVER_RESTART"
  return False,"RUNNING_PROCESS_REQUIRES_DRAIN_AND_NATIVE_OWNER"
 if live_state not in STOPPED:return False,"SUPERVISOR_NOT_EXPLICITLY_STOPPED"
 if name.startswith("nox_autonomic_"):
  return True,"PEER_RECOVERY_ALLOWED"
 # Supervisor STOPPED can be an intentional manual stop. Respect it.
 # Explicit FATAL/BACKOFF/EXITED means failed or unexpectedly exited.
 if live_state=="STOPPED":
  return False,"MANUAL_STOP_MAY_BE_INTENTIONAL"
 if record.get("group") in ("G1","G2"):
  return True,"HOUSEKEEPING_START_ALLOWED"
 return False,"PRODUCTION_REQUIRES_NATIVE_OWNER"

def budget_ok(root,name,manifest):
 now=time.time()
 x,_=read_json(votes_dir(root)/"recovery_budget.json",131072)
 if x is None:x={"schema":SCHEMA,"events":[]}
 events=x.get("events",[])
 if type(events) is not list:events=[]
 events=[v for v in events if type(v) is dict and
        isinstance(v.get("at"),(int,float)) and now-v["at"]<3600]
 number=sum(v.get("name")==name for v in events)
 if number>=2:return False,"RESTART_BUDGET_EXHAUSTED",x
 recent=max([v["at"] for v in events if v.get("name")==name] or [0])
 if now-recent<600:return False,"COOLDOWN_ACTIVE",x
 global_events=[v for v in events if now-v["at"]<60]
 if len(global_events)>=MAX_ACTIONS:return False,"HOST_RESTART_STORM",x
 x["events"]=events
 return True,"BUDGET_OK",x

def recover(root,role,manifest,observations):
 actions=[]
 directory=votes_dir(root)
 directory.mkdir(parents=True,exist_ok=True)
 records={x["name"]:x for x in manifest["services"]}
 lock=directory/"recovery.lock"
 with lock.open("a+") as f:
  fcntl.flock(f.fileno(),fcntl.LOCK_EX)
  # A fresh supervisor read is required INSIDE the exclusive action lock.
  latest=all_status()
  if latest is None:return [{"state":"HOLD_NO_SUPERVISOR","role":role}]
  for name,obs in observations.items():
   if obs["failed_count"]<3:continue
   if len(actions)>=2:break
   r=records[name]
   live=latest.get(name,"UNKNOWN")
   if live in STOPPED:
    suggestion={"action":"START_STOPPED","supervisor":live}
   elif (live=="RUNNING" and name in SAFE_STALE_RESTART and
         obs.get("functional") in ("STALE_FUNCTION","FUNCTION_FAILED","FUNCTION_SCHEMA_MISMATCH")):
    current_fn=function_probe(root,r)
    if current_fn!=obs["functional"]:continue
    suggestion={"action":"RESTART_STALE_RUNNING","supervisor":live,
                "functional":current_fn}
   else:continue
   if not read_quorum(root,name,suggestion,
                      single_peer_recovery=(name in ROLE_NAMES.values())):
    continue
   allowed,reason=allowed_recovery(r,suggestion,live,manifest)
   if not allowed:continue
   okay,why,budget=budget_ok(root,name,manifest)
   if not okay:continue
   # Only exact allowlisted Supervisor program name; no shell or file edits.
   command="restart" if suggestion["action"]=="RESTART_STALE_RUNNING" else "start"
   proc=sup(command,name,timeout=18)
   attempted=proc is not None
   after=all_status()
   new=(after or {}).get(name,"UNKNOWN")
   # Actual functionality not assumed even if Supervisor returns RUNNING.
   fn=function_probe(root,r) if new=="RUNNING" else "NOT_RUNNING"
   event={"at":time.time(),"name":name,"role":role,
          "action":"supervisorctl "+command,"before":live,"after":new,
          "supervisor_exit":proc.returncode if proc else None,
          "functional_postcheck":fn,"native_acceptance":"NOT_ATTESTED",
          "result":"START_ATTEMPTED_NOT_ACCEPTED"}
   budget["events"].append(event)
   atomic(directory/"recovery_budget.json",budget)
   actions.append(event)
 return actions

def truthful_report(root,role,manifest,observations,actions):
 missing=[name for name,x in observations.items() if x["supervisor"] not in
          ("RUNNING","STARTING")]
 degraded=[name for name,x in observations.items() if x["supervisor"]=="RUNNING"
           and x["functional"] in ("STALE_FUNCTION","FUNCTION_FAILED",
                                   "FUNCTION_SCHEMA_MISMATCH","FUNCTION_UNKNOWN")]
 functional={name:x["functional"] for name,x in observations.items()}
 output={"schema":SCHEMA,"role":role,"observed_at_utc":utc(),
   "roles_observed":len(observations),
   "supervisor_not_running":missing,"functional_degradation_candidates":degraded,
   "functional_states":functional,
   "recoveries_attempted":actions,
   "independently_accepted_task_count":"NOT_ATTESTED",
   "native_auto15_count":"NOT_ATTESTED",
   "model_generation_e2e":"NOT_ATTESTED",
   "two_or_more_votes_required_for_nonpeer_actions":True,
   "both_other_microcontrollers_monitored":True,
   "protected_native_roles_restarted":False,
   "program_currently_active":"YES_THIS_PROCESS",
   "stop_epoch_override":False,"owner_queue_writes":0,
   "model_downloads":0,
   "source_policy":"NOX_V12_CANON_AND_K1_PRESENT_STATE"}
 atomic(votes_dir(root)/(role+".report.json"),output)
 return output

def once(root,role,allow_recover=True):
 if role not in ROLE_NAMES:raise ValueError("INVALID_CONTROLLER_ROLE")
 root=Path(root)
 d=policy(root)
 raw=all_status()
 observations,counts=structural_status(root,d,raw,role)
 atomic(state_path(root,role),{"schema":SCHEMA,"role":role,
       "observed_at_epoch":time.time(),"counts":counts})
 record_votes(root,role,observations,d)
 actions=recover(root,role,d,observations) if allow_recover else []
 return truthful_report(root,role,d,observations,actions)

def run():
 p=argparse.ArgumentParser()
 p.add_argument("--root",default="/workspace/nox")
 p.add_argument("--role",choices=list(ROLE_NAMES),required=True)
 p.add_argument("--once",action="store_true")
 p.add_argument("--serve",action="store_true")
 p.add_argument("--interval",type=int,default=45)
 p.add_argument("--observe-only",action="store_true")
 args=p.parse_args()
 if not(args.once or args.serve):p.error("--once or --serve required")
 if not MIN_TICK<=args.interval<=MAX_TICK:p.error("invalid interval")
 root=Path(args.root)
 if not (root/"state").is_dir() or not (root/"control_repo/.git").is_dir():
  raise SystemExit("HOLD_NOT_A_VERIFIED_K1_ROOT")
 directory=votes_dir(root)
 directory.mkdir(parents=True,exist_ok=True)
 fd=(directory/(args.role+".lifetime.lock")).open("a+")
 try:fcntl.flock(fd.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
 except BlockingIOError:raise SystemExit("HOLD_ROLE_ALREADY_RUNNING")
 if args.once:
  output=once(root,args.role,allow_recover=not args.observe_only)
  print(json.dumps({"role":args.role,"failures":len(output["supervisor_not_running"]),
        "actions":len(output["recoveries_attempted"]),
        "COMBANK":"NOT_ATTESTED"},sort_keys=True));return
 running=[True]
 signal.signal(signal.SIGTERM,lambda *_:running.__setitem__(0,False))
 signal.signal(signal.SIGINT,lambda *_:running.__setitem__(0,False))
 while running[0]:
  try:
   output=once(root,args.role,allow_recover=not args.observe_only)
   print(json.dumps({"role":args.role,"state":"OBSERVING",
         "missing":len(output["supervisor_not_running"]),
         "actions":len(output["recoveries_attempted"]),
         "native_15":"NOT_ATTESTED"},sort_keys=True),flush=True)
  except Exception as e:
   print(json.dumps({"role":args.role,"state":"HOLD_OBSERVER_FAULT",
         "reason":type(e).__name__},sort_keys=True),flush=True)
  for _ in range(args.interval):
   if not running[0]:break
   time.sleep(1)
if __name__=="__main__":run()
