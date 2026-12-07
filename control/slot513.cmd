#!/usr/bin/env bash
# NOX K1: prove actual status of 15 AUTO with a PRIVATE Drive receipt.
# No new queue, no task claims, no service changes, no secrets in report.
set -Eeuo pipefail
umask 077
R=/workspace/nox
test -d "$R/state" && test -d "$R/control_reports" || { echo "NOX513=HOLD_ROOT"; exit 75; }
command -v python3 >/dev/null 2>&1 || { echo "NOX513=HOLD_PYTHON"; exit 75; }
cat > "$R/ops/nox_v12_auto15_receipt_513.py" <<'PY'
#!/usr/bin/env python3
"""Read-only live K1 evidence + private Drive handoff, no token disclosure."""
import datetime,hashlib,json,math,os,re,stat,subprocess,tempfile,time,urllib.request
from pathlib import Path
from configparser import RawConfigParser
ROOT=Path("/workspace/nox")
REPORT=ROOT/"control_reports"/"nox_v12_auto15_runtime_513.json"
BASENAME="NOX_K1_AUTO15_RUNTIME.json"
LIMIT=262144
ID=re.compile(r"^[A-Za-z0-9_.:-]{1,128}$")
NAME=re.compile(r"^[a-zA-Z0-9_-]{1,64}$")
def utc():
 return datetime.datetime.now(datetime.timezone.utc).isoformat()
def call(args,timeout=5):
 try:
  p=subprocess.run(args,capture_output=True,text=True,timeout=timeout,check=False)
  return (p.returncode,p.stdout[:150000])
 except (OSError,subprocess.TimeoutExpired):
  return (124,"")
def read_json(p,maximum=262144):
 try:
  fd=os.open(str(p),os.O_RDONLY|os.O_NONBLOCK|getattr(os,"O_NOFOLLOW",0))
  with os.fdopen(fd,"rb") as f:
   s=os.fstat(f.fileno())
   if not stat.S_ISREG(s.st_mode) or s.st_size>maximum:return None
   return json.loads(f.read(maximum+1))
 except (OSError,TypeError,ValueError):
  return None
def bound_number(x,lowest=0,highest=1000000):
 return type(x) in (float,int) and math.isfinite(x) and lowest<=x<=highest
def get_queue():
 req=urllib.request.Request("http://127.0.0.1:8790/canon/queue")
 op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
 try:
  with op.open(req,timeout=3) as r:
   b=r.read(LIMIT+1)
   if len(b)>LIMIT:return {"state":"OVERSIZED","http":r.status}
   q=json.loads(b)
   if not isinstance(q,dict):return {"state":"UNTRUSTED_SCHEMA","http":r.status}
   out={"state":"READ_ONLY","http":r.status,"keys":sorted(str(k)[:64] for k in q)[:30]}
   for k in ("active","accepted","pending","count"):
    if bound_number(q.get(k),0,10000000):out[k]=q[k]
   leases=q.get("active_leases",q.get("leases"))
   if isinstance(leases,list):
    selected=[]
    for row in leases[:300]:
     if not isinstance(row,dict):continue
     tid=row.get("task_id");worker=row.get("slot_id",row.get("worker_id"))
     if not (isinstance(tid,str) and ID.fullmatch(tid)
             and isinstance(worker,str) and ID.fullmatch(worker)):continue
     l={"task_id":tid,"worker_id":worker}
     for field in ("state","status","revision","attempt","fence","stop_epoch"):
      x=row.get(field)
      if isinstance(x,str) and len(x)<=30:l[field]=x
      elif type(x) is int and 0<=x<=999999999:l[field]=x
     selected.append(l)
    out["lease_candidates"]=selected[:30]
    out["lease_candidate_count"]=len(selected)
    out["lease_independently_verified"]=False
   return out
 except Exception as e:
  return {"state":"UNREACHABLE","reason":type(e).__name__}
def inspect():
 info={"schema":"nox.k1.15auto.readonly.v1","observed_at_utc":utc(),
 "source":"K1_PROBE_IF_ACTUALLY_EXECUTED","target_auto":15,
 "native_running_accepted":"UNVERIFIED","no_second_queue":True,
 "modifications_to_stop_s03_owner_combank":0}
 r=call(["git","-C",str(ROOT/"control_repo"),"rev-parse","HEAD"])
 if r[0]==0 and re.fullmatch(r"[a-f0-9]{40}\n?",r[1]):info["control_sha"]=r[1].strip()
 s=read_json(ROOT/"control_reports"/"nox_auto15_activation_512.json")
 if isinstance(s,dict):
  info["slot512"]={k:s[k] for k in ("status","reason","source_installed","owner_integration",
                  "synthetic_selftest_passed","native_auto_verified","observed_at_utc")
                   if k in s and type(s[k]) in (str,int,bool)}
 else:info["slot512"]={"state":"NO_K1_RECEIPT"}
 mod=ROOT/"ops"/"nox_v12_15_owner_bridge.py"
 if mod.is_file() and not mod.is_symlink():
  try:info["module_sha256"]=hashlib.sha256(mod.read_bytes()[:1000000]).hexdigest()
  except OSError:pass
 p=ROOT/"state"/"poller.hb"
 try:info["poller_heartbeat_age_s"]=max(0,round(time.time()-p.stat().st_mtime,1))
 except OSError:info["poller_heartbeat_age_s"]=None
 try:
  fs=os.statvfs(str(ROOT))
  info["resources"]={"disk_free_gib":round(fs.f_bavail*fs.f_frsize/1073741824,3),
   "disk_free_pct":round(100*fs.f_bavail/max(1,fs.f_blocks),2)}
 except OSError:info["resources"]={}
 try:
  mem={}
  for line in Path("/proc/meminfo").read_text().splitlines():
   if line.startswith(("MemTotal:","MemAvailable:")):
    k,v=line.split(":",1);mem[k]=int(v.strip().split()[0])
  if mem.get("MemTotal",0)>0:
   info["resources"]["system_ram_available_pct"]=round(mem.get("MemAvailable",0)/mem["MemTotal"]*100,2)
  cg=Path("/sys/fs/cgroup")
  mx=(cg/"memory.max").read_text().strip();cur=(cg/"memory.current").read_text().strip()
  if mx.isdigit() and cur.isdigit():
   info["resources"]["cgroup_ram_headroom_pct"]=round(max(0,(int(mx)-int(cur))*100/max(1,int(mx))),2)
 except (OSError,ValueError):pass
 rc,sv=call(["supervisorctl","status"],timeout=8)
 if rc==0:
  rows={}
  for line in sv.splitlines()[:1000]:
   m=re.match(r"^(\S{1,100})\s+(RUNNING|STOPPED|STARTING|BACKOFF|FATAL|EXITED|UNKNOWN)",line)
   if m:rows[m[1]]=m[2]
  tally={}
  for state in rows.values():tally[state]=tally.get(state,0)+1
  info["supervisor"]={"summary":tally,
   "critical":{k:v for k,v in rows.items() if re.search(
       r"nox_control_poll|nox_channels|nox_bringup_watch|nox_v12_continuity|"
       r"nox_self_impl|cascade|combank|task_admin|canon",k,re.I)},
   "running_services_not_equal_running_tasks":True}
 else:info["supervisor"]={"state":"UNAVAILABLE"}
 rc,raw=call(["nvidia-smi","--query-gpu=index,memory.total,memory.free,utilization.gpu",
  "--format=csv,noheader,nounits"],timeout=5)
 if rc==0:
  out=[]
  for line in raw.splitlines()[:12]:
   try:
    a,b,c,d=[float(v.strip()) for v in line.split(",")]
    out.append({"gpu_index":int(a),"vram_total_mib":round(b),
      "vram_free_mib":round(c),"util_pct":round(d,1)})
   except (ValueError,TypeError):pass
  info["resources"]["gpu_summary"]=out
 info["queue"]=get_queue()
 # SANITIZED telemetry for triple CPU reflex controllers, no task contents.
 boot=read_json(ROOT/"control_reports"/"nox_autonomic_triple_519.json")
 if isinstance(boot,dict) and boot.get("schema")=="nox.k1.autonomic-triple-519.v12":
  info["autonomic_519"]={k:boot.get(k) for k in (
   "observed_at_utc","phase","reason","host_bootchain",
   "controllers_configured","controllers_not_running","native_15_running")}
 else:info["autonomic_519"]={"state":"NO_K1_SLOT519_RECEIPT"}
 roles={}
 for role in ("A","B","C"):
  p=ROOT/"state/nox_autonomic"/(role+".report.json")
  doc=read_json(p)
  if isinstance(doc,dict) and doc.get("schema")=="nox.autonomic.cpu-micro.v12":
   actions=doc.get("recoveries_attempted",[])
   roles[role]={"observed_at_utc":doc.get("observed_at_utc"),
    "monitored_services":doc.get("roles_observed"),
    "missing_supervisor":len(doc.get("supervisor_not_running",[])),
    "degraded_services":len(doc.get("functional_degradation_candidates",[])),
    "recovery_attempts":len(actions) if isinstance(actions,list) else None,
    "combank_accepted":"NOT_ATTESTED"}
   try:roles[role]["age_seconds"]=round(max(0,time.time()-p.stat().st_mtime),1)
   except OSError:pass
  else:roles[role]={"state":"NO_K1_ROLE_REPORT"}
 info["autonomic_cpu_triple"]=roles
 model_inv=read_json(ROOT/"control_reports"/"nox_models_boot_inventory_v12.json")
 if isinstance(model_inv,dict) and model_inv.get("schema")=="nox.model-boot-inventory.v12":
  info["model_boot_inventory"]={k:model_inv.get(k) for k in (
   "observed_at_utc","state","registered_entries","roles_inspected",
   "local_dirs_with_files","weights_downloaded","gpu_model_startup")}
 else:info["model_boot_inventory"]={"state":"NO_K1_MODEL_INVENTORY"}
 # Bounded global SelfState + mega-patch bootstrap telemetry only; no secret
 # data or S03 content is exported by the private runtime receipt.
 selfview=read_json(ROOT/"control_reports/nox_metacognition_v12.json")
 if isinstance(selfview,dict) and selfview.get("schema")=="nox.metacognition.global.v12":
  view=selfview.get("global_selfview") or {}
  observation=selfview.get("observed_at_utc")
  issues=selfview.get("current_blockers",[])
  info["metacognition_v12"]={"observed_at_utc":observation,
      "blocker_count":len(issues) if isinstance(issues,list) else None,
      "blockers":issues[:15] if isinstance(issues,list) else [],
      "operational_state":view.get("operational_state"),
      "s03_memory_source":"EXISTING_S03_NOT_COPIED",
      "physical_15_running":"UNVERIFIED",
      "combank_accepted":"UNVERIFIED"}
  try:info["metacognition_v12"]["age_seconds"]=round(max(0,time.time()-
       (ROOT/"control_reports/nox_metacognition_v12.json").stat().st_mtime),1)
  except OSError:pass
 else:info["metacognition_v12"]={"state":"NO_K1_GLOBAL_SELFSTATE"}
 meta_boot=read_json(ROOT/"control_reports/nox_metacognition_megapatch_518.json")
 if isinstance(meta_boot,dict) and meta_boot.get("schema")=="nox.k1.metacognition.megapatch.518":
  info["metacognition_boot_518"]={k:meta_boot.get(k) for k in (
       "global_metacognition_source","chat_source_binding",
       "architect_three_coders_private_source","supervisor","reason",
       "observed_at_utc")}
 else:info["metacognition_boot_518"]={"state":"NO_SLOT518_RECEIPT"}
 # READ-ONLY sanitized progress from the source-backed global CARD factory.
 global_report=ROOT/"control_reports"/"nox_global_ops_v12_runtime.json"
 rep=read_json(global_report)
 if isinstance(rep,dict) and rep.get("schema")=="nox.global-operations.v12":
  queue=rep.get("incumbent_queue",{})
  candidates=rep.get("candidate_cards",{})
  info["global_real_cards"]={
   "state":rep.get("global_supercontext_state"),
   "observed_at_utc":rep.get("observed_at_utc"),
   "source_file":rep.get("source",{}).get("path"),
   "source_git_blob":rep.get("source",{}).get("git_blob"),
   "created_real_card_candidates":candidates.get("created",0),
   "distinct_incumbent_ids_observed":queue.get("distinct_task_ids_observed"),
   "role_distribution":rep.get("roles"),
   "blockers":rep.get("blockers",[])[:15],
   "real_15_running":"UNVERIFIED","combank_accepted":"UNVERIFIED"}
  try:info["global_real_cards"]["age_seconds"]=round(max(0,time.time()-global_report.stat().st_mtime),1)
  except OSError:pass
 else: info["global_real_cards"]={"state":"NO_K1_GLOBAL_CARD_RECEIPT"}
 boot517=ROOT/"control_reports"/"nox_global_ops_517.json"
 b=read_json(boot517)
 if isinstance(b,dict) and b.get("schema")=="nox.k1.global-24x7.install.v12":
  info["global_517_boot"]={k:b.get(k) for k in ("state","reason","supervisor","source_staged","observed_at_utc")}
 else: info["global_517_boot"]={"state":"NO_SLOT517_BOOT_RECEIPT"}
 # Stage-516 and process-local runtime are NOT native owner/CAS accepted work.
 p516=ROOT/"control_reports"/"nox_selfwork15_516.json"
 sw16=read_json(p516)
 if isinstance(sw16,dict) and sw16.get("schema")=="nox.k1.selfwork15.install.v12":
  info["selfwork15_516"]={k:sw16.get(k) for k in (
      "state","reason","source_staged","supervisor","configured_auto_slots",
      "real_model_tasks_active","physical_model_generation",
      "combank_accepted","native_owner_cas_claims","observed_at_utc")}
  try:info["selfwork15_516"]["age_seconds"]=round(max(0,time.time()-p516.stat().st_mtime),1)
  except OSError:pass
 else:info["selfwork15_516"]={"state":"NO_K1_SLOT516_RECEIPT"}
 progress=read_json(ROOT/"state/selfwork/runtime_staging15.json")
 if isinstance(progress,dict) and progress.get("schema")=="nox.selfwork.staging15.v12":
  info["selfwork15_active"]={
    "pid":progress.get("pid"),
    "configured_slots":progress.get("configured_slots"),
    "active_task_ids":progress.get("active_task_ids",[])[:15],
    "accepted_by_combank":False,
    "source":"PROCESS_LOCAL_RUNTIME_IF_FRESH"}
  try:info["selfwork15_active"]["age_seconds"]=round(max(0,time.time()-
       (ROOT/"state/selfwork/runtime_staging15.json").stat().st_mtime),1)
  except OSError:pass
 else:info["selfwork15_active"]={"state":"NO_PROCESS_LOCAL_RUNTIME"}
 # K1 owner/CAS runtime state is an independent receipt. Never infer from CI.
 owner=read_json(ROOT/"control_reports"/"nox_v12_auto15_native_514.json")
 if isinstance(owner,dict) and owner.get("schema")=="nox.k1.15auto.megapatch.v1":
  info["native_514"]={k:owner[k] for k in (
   "state","reason","native_owner_lease_count",
   "physical_concurrency_independently_verified",
   "authoritative_COMBANK_accepted","observed_at_utc")
   if k in owner and type(owner[k]) in (str,int,bool)}
  # Reflect age explicitly; a stale owner report is not evidence of live workers.
  try:
   info["native_514"]["age_seconds"]=round(max(0,time.time()-
       (ROOT/"control_reports"/"nox_v12_auto15_native_514.json").stat().st_mtime),1)
  except OSError:pass
 else:
  info["native_514"]={"state":"NO_K1_NATIVE_RECEIPT"}
 manager=read_json(ROOT/"state"/"manager_inventory_v12.json")
 if isinstance(manager,dict) and manager.get("schema")=="nox.manager-inventory.v12":
  info["manager_v12"]={"observed_at_utc":manager.get("observed_at_utc"),
       "holds":manager.get("holds",[])[:15] if isinstance(manager.get("holds"),list) else [],
       "queue_mutations":manager.get("queue_mutations"),
       "native_15_running":manager.get("native_15_running")}
 if info["resources"].get("disk_free_pct",0)<10:
  info.setdefault("resource_holds",[]).append("DISK_BELOW_10PCT_OR_UNKNOWN")
 if info["resources"].get("cgroup_ram_headroom_pct",0)<15:
  info.setdefault("resource_holds",[]).append("CGROUP_MEMORY_HEADROOM_BELOW_15PCT_OR_UNKNOWN")
 if info["slot512"].get("owner_integration") is not True:
  info.setdefault("resource_holds",[]).append("OWNER_NATIVE_CALLSITE_NOT_VERIFIED")
 return info
def atomic(path,data):
 path.parent.mkdir(parents=True,exist_ok=True)
 fd,p=tempfile.mkstemp(prefix=".nox513-",dir=path.parent)
 try:
  with os.fdopen(fd,"wb") as w:
   w.write(data);w.flush();os.fsync(w.fileno())
  os.chmod(p,0o600);os.replace(p,path)
 finally:
  if os.path.exists(p):os.unlink(p)
def remotes():
 exe=call(["rclone","version"],timeout=4)
 if exe[0]!=0:return []
 configs=[Path.home()/".config/rclone/rclone.conf",Path("/root/.config/rclone/rclone.conf"),
   ROOT/"rclone.conf",ROOT/".config/rclone/rclone.conf"]
 found=[]
 for path in configs:
  if not path.is_file() or path.is_symlink():continue
  p=RawConfigParser()
  try:p.read(str(path))
  except Exception:continue
  for section in p.sections():
   if (NAME.fullmatch(section) and p.get(section,"type",fallback="")=="drive"
       and p.get(section,"token",fallback="")
       and not p.get(section,"service_account_file",fallback="")
       and not p.get(section,"service_account_credentials",fallback="")
       and not p.get(section,"team_drive",fallback="")):
    found.append((str(path),section))
 return found
def upload(path,data):
 digest=hashlib.sha256(data).hexdigest()
 for cfg,remote in remotes()[:5]:
  env=dict(os.environ,RCLONE_CONFIG=cfg)
  try:
   dest=remote+":"+BASENAME
   p=subprocess.run(["rclone","copyto",str(path),dest,"--transfers","1"],
    env=env,capture_output=True,timeout=50,check=False)
   if p.returncode!=0:continue
   p=subprocess.run(["rclone","cat",dest],env=env,capture_output=True,timeout=25,check=False)
   if p.returncode==0 and hashlib.sha256(p.stdout).hexdigest()==digest:
    return {"state":"UPLOAD_PRIVATE_DRIVE_VERIFIED","filename":BASENAME,
            "sha256":digest,"bytes":len(data)}
  except (OSError,subprocess.TimeoutExpired):
   continue
 return {"state":"HOLD_NO_PRIVATE_DRIVE_WRITE_RECEIPT","filename":BASENAME}
def main():
 report=inspect()
 body=(json.dumps(report,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
 atomic(REPORT,body)
 print("NOX513_K1_NATIVE="+str(report["native_running_accepted"]))
 print("NOX513_K1_SLOT512="+str(report.get("slot512",{}).get("status","UNKNOWN")))
 print("NOX513_K1_RESOURCES="+json.dumps(report["resources"],sort_keys=True,ensure_ascii=False)[:500])
 up=upload(REPORT,body)
 print("NOX513_PRIVATE_REPORT="+json.dumps(up,sort_keys=True,ensure_ascii=False))
 print("NOX513_LOCAL_REPORT="+str(REPORT))
if __name__=="__main__":main()
PY
chmod 700 "$R/ops/nox_v12_auto15_receipt_513.py"
python3 -B "$R/ops/nox_v12_auto15_receipt_513.py"
