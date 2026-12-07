#!/usr/bin/env python3
"""NOX v12.7 — single-owner, fail-closed K1 activation and safe capacity recovery.

The reviewed command slot is the owner-authorized entrypoint. This program
never modifies S03, task queues, weight bytes, or model owner leases, and
never assumes that a recorded model or HTTP 200 means working intelligence.
It can clean reproducible waste with the existing nox_lymph, write native
resource routing policy, launch low-power observers, and stage exact
allowlisted micro-models if every independent capacity gate passes.
"""
from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import stat
import subprocess
import sys
import time

SCHEMA="nox.megactivate.k1.v12.7"
MAP_BLOB="f45b6bed31d3008762f4539ae68acc06b62f465f"
MICRO_NAMES=("silero-vad","coderankembed-gguf","dinov2-small",
             "qwen3-reranker-0.6b")
MODEL_MAX_BYTES={"silero-vad":50_000_000,"coderankembed-gguf":350_000_000,
                 "dinov2-small":260_000_000,"qwen3-reranker-0.6b":1_450_000_000}
OBSERVERS=("nox_metacognition_v12","nox_identity_autoreg_v12",
           "nox_autonomic_a_v12","nox_autonomic_b_v12",
           "nox_autonomic_c_v12")
STOP_NAMES=("STOP","STOP_ALL","stop.active","stop_global",
            "NOX_STOP","owner_stop.active")
RETIRE_ONLY={"model_sha_mismatch":"HOLD","unknown_model":"HOLD",
             "active_model":"NEVER","s03":"NEVER","backup":"REVIEW",
             "temporary_reproducible":"LYMPH_TIER1"}
REPORT="NOX_MEGA_ACTIVATION_V12_7"
MAX_TEXT=16000
MAX_REPORT=1_000_000

def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")

def file_bytes(path,limit=4_000_000):
    fd=os.open(str(path),os.O_RDONLY | os.O_NONBLOCK |
               getattr(os,"O_NOFOLLOW",0))
    with os.fdopen(fd,"rb") as f:
        st=os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_size>limit:raise ValueError("BAD_SOURCE_FILE")
        data=f.read(limit+1)
    if len(data)>limit:raise ValueError("SOURCE_TOO_LARGE")
    return data

def source_json(path):
    d=json.loads(file_bytes(path))
    if not isinstance(d,dict):raise ValueError("INVALID_SOURCE_OBJECT")
    return d

def blob_sha(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\x00"+data).hexdigest()

def atomic_json(path,obj):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    import tempfile
    fd,tmp=tempfile.mkstemp(prefix=".nox-mega-",dir=str(path.parent))
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(obj,f,ensure_ascii=False,sort_keys=True,allow_nan=False)
            f.write("\n");f.flush();os.fsync(f.fileno())
        os.chmod(tmp,0o600);os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def clean_text(s):
    s=str(s).replace("\r","")[:MAX_TEXT]
    return re.sub(r"(?i)(hf_[a-z0-9]{12,}|gh[pousr]_[a-z0-9]{12,}|token[=:][^\s]+)",
                  "[REDACTED]",s)

def run(argv,timeout=60,env=None,cwd=None):
    """No shell interpolation. Kill entire process group on a timeout."""
    try:
        p=subprocess.Popen(argv,stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                           text=True,encoding="utf-8",errors="replace",
                           cwd=cwd,env=env,start_new_session=True)
        try:
            stdout,_=p.communicate(timeout=timeout)
            rc=p.returncode
        except subprocess.TimeoutExpired:
            try:os.killpg(p.pid,signal.SIGKILL)
            except OSError:pass
            stdout,_=p.communicate(timeout=10)
            rc=124
        return {"rc":rc,"stdout_tail":clean_text(stdout[-MAX_TEXT:])}
    except (OSError,ValueError) as e:
        return {"rc":125,"error":type(e).__name__}

def resources(root):
    d={"measured_at_utc":now(),"disk":{},"ram":{},"gpu":{},"cpu_quota":{}}
    try:
        s=os.statvfs(root)
        d["disk"]={"state":"MEASURED","free_gib":round(s.f_bavail*s.f_frsize/2**30,2),
                   "free_pct":round(100*s.f_bavail/max(s.f_blocks,1),2)}
    except OSError:d["disk"]={"state":"UNKNOWN"}
    try:
        c=Path("/sys/fs/cgroup")
        limit=(c/"memory.max").read_text().strip()
        current=(c/"memory.current").read_text().strip()
        if limit.isdecimal() and current.isdecimal() and int(limit)>0:
            limit,current=int(limit),int(current)
            d["ram"]={"state":"MEASURED","limit_gib":round(limit/2**30,2),
                      "free_gib":round(max(0,limit-current)/2**30,2),
                      "headroom_pct":round(100*max(0,limit-current)/limit,2)}
        else:d["ram"]={"state":"UNKNOWN"}
        v=(c/"cpu.max").read_text().split()
        if len(v)==2 and v[0].isdecimal() and v[1].isdecimal():
            d["cpu_quota"]={"state":"MEASURED","cores":round(int(v[0])/int(v[1]),2)}
        else:d["cpu_quota"]={"state":"UNKNOWN"}
    except (OSError,ValueError,ZeroDivisionError):
        d["ram"]={"state":"UNKNOWN"}
    g=run(["nvidia-smi","--query-gpu=memory.free,memory.total",
           "--format=csv,noheader,nounits"],timeout=7)
    values=[]
    if g["rc"]==0:
        for line in g.get("stdout_tail","").splitlines():
            try:
                free,total=(int(x.strip()) for x in line.split(","))
                if 0<=free<=total and total>0:
                    values.append({"free_mib":free,"total_mib":total})
            except (ValueError,TypeError):
                continue
    d["gpu"]={"state":"MEASURED" if values else "UNKNOWN","devices":values}
    return d

def stop_marker(root):
    return [p for n in STOP_NAMES if (p:=root/"state"/n).exists()]

def supervisor():
    r=run(["supervisorctl","status"],timeout=12)
    status={}
    if r["rc"]==0:
        for line in r.get("stdout_tail","").splitlines():
            bits=line.split()
            if len(bits)>=2:status[bits[0]]=bits[1]
    return r,status

def model_presence(root,model):
    p=model.get("path")
    if not isinstance(p,str) or not p.startswith("models/") or ".." in Path(p).parts:
        return "BAD_MODEL_MAP_PATH"
    target=root/p
    if target.is_symlink():return "SYMLINK_HOLD"
    if not target.is_dir():return "MISSING"
    cnt=0
    for base,dirs,files in os.walk(target,followlinks=False):
        dirs[:]=[d for d in dirs if not (Path(base)/d).is_symlink()]
        for name in files:
            fp=Path(base)/name
            if fp.is_symlink():continue
            if name.endswith((".gguf",".safetensors",".onnx",".bin",".pt")):
                try:
                    if fp.stat().st_size>0:cnt+=1
                except OSError:pass
            if cnt:break
        if cnt:break
    return "WEIGHT_FILES_PRESENT_NOT_ATTESTED" if cnt else "MISSING_OR_INCOMPLETE"

def model_size_cap_ok(name,model):
    sz=model.get("size_gb")
    if isinstance(sz,(int,float)) and sz>0 and sz*1e9>MODEL_MAX_BYTES[name]:
        return False
    return True

def preflight(root,repo):
    if root!=Path("/workspace/nox") or not (repo/".git").is_dir():
        raise ValueError("HOLD_NOT_VERIFIED_K1_ROOT")
    deploy=repo/"deploy"
    src=file_bytes(deploy/"model_map.json")
    if blob_sha(src)!=MAP_BLOB:raise ValueError("HOLD_MODEL_MAP_SHA_CHANGED")
    mm=json.loads(src)
    if not isinstance(mm,list) or len(mm)!=91 or len({x["name"] for x in mm})!=91:
        raise ValueError("HOLD_NOT_91_UNIQUE_MODELS")
    micro=source_json(deploy/"nox_micro_runtime_policy_v12_6.json")
    if micro.get("source_model_map_blob_sha")!=MAP_BLOB or len(micro.get("roles",[]))!=28:
        raise ValueError("HOLD_MICRO_POLICY_DRIFT")
    manifest=source_json(deploy/"nox_model_printpatch_manifest_v12_6.json")
    if manifest.get("source_map",{}).get("git_blob_sha")!=MAP_BLOB:
        raise ValueError("HOLD_PLAN_MODEL_DRIFT")
    reg=source_json(deploy/"nox_supercode_v12_contract.json")
    if reg.get("schema")!="nox.supercode.registry.v12.4" or len(reg.get("entries",[]))<4406:
        raise ValueError("HOLD_CANONICAL_ID_REGISTRY_MISSING")
    return deploy,mm,micro,manifest,reg

def swap_policy(micro,mm):
    byname={m["name"]:("MOD-"+str(i+1).zfill(3)) for i,m in enumerate(mm)}
    return {"schema":"nox.swap.resource-routing.v12.7",
      "source":"deploy/nox_micro_runtime_policy_v12_6.json",
      "observed_at_utc":now(),"status":"CONFIG_WRITTEN_NATIVE_LEASE_NOT_BOUND",
      "foreground_priority":"NOX_MAIN", "gpu":{"chat_first":True,
         "max_parallel_heavy_weight_sets":1,
         "keep_main_and_native_projector_together":True,
         "reserve_vram_mib":4096,
         "never_evict_live_chat":True,
         "STOP_epoch_checked_by_incumbent_owner":True,
         "no_manual_GPU_context_takeover":True},
      "cpu":{"always_on":["deterministic_selfstate","heartbeat",
                          "time_orientation","identity_monitor"],
             "neural_models_on_demand":True,
             "single_new_resident_neural_model_default":0,
             "no_permanent_extra_billion_parameter_models":True},
      "storage":{"weights_single_master":True,
                 "ram_cache_ttl":"owner controlled; not new independent cache",
                 "tmpfs_download_cache_prune":True,
                 "cleanup_owner":"nox_lymph"},
      "task_guards":["native STOP","single queue owner","COMBANK after critic",
                     "CRITIC_REVISION_FINAL_REVIEW"],
      "model_routes":[{"role_id":v["id"],"function":v["name"],
                       "candidates":[byname[n] for n in v["model_names"] if n in byname],
                       "residency":v["residency"],"device":v["device"],
                       "enabled_live":False}
                      for v in micro["roles"]]}

def observers(root,deploy,report,allow_install):
    py=sys.executable
    once=[
       ("metacognition", [py,"-I",str(deploy/"nox_metacognition_v12.py"),
                          "--root",str(root),"--once"],40),
       ("identity", [py,"-I",str(deploy/"nox_identity_autoreg_v12.py"),
                     "--root",str(root),"--functions","--supervisor",
                     "--export-passport"],105)
    ]
    for name,args,deadline in once:
        r=run(args,deadline)
        report["observer_probes"][name]=r
    for role in ("A","B","C"):
        r=run([py,"-I",str(deploy/"nox_autonomic_micro_v12.py"),
               "--root",str(root),"--role",role,"--once","--observe-only"],22)
        report["observer_probes"]["micro_"+role]=r
    if not allow_install or any(r["rc"]!=0 for r in report["observer_probes"].values()):
        report["observer_install"]="HOLD_PROBE_OR_MEMORY_GATE"
        return
    config_dir=Path("/etc/supervisor/conf.d")
    if os.geteuid()!=0 or not config_dir.is_dir():
        report["observer_install"]="HOLD_SUPERVISOR_OWNER"
        return
    runstate,status=supervisor()
    if runstate["rc"]!=0:
        report["observer_install"]="HOLD_SUPERVISOR_UNAVAILABLE"
        return
    definitions={
      "nox_metacognition_v12":[py,"-I",str(deploy/"nox_metacognition_v12.py"),
                               "--root",str(root),"--serve","--interval","90"],
      "nox_identity_autoreg_v12":[py,"-I",str(deploy/"nox_identity_autoreg_v12.py"),
                                  "--root",str(root),"--watch","--interval","180",
                                  "--functions","--supervisor","--export-passport"],
    }
    for role in ("A","B","C"):
        definitions["nox_autonomic_"+role.lower()+"_v12"]=[
          py,"-I",str(deploy/"nox_autonomic_micro_v12.py"),
          "--root",str(root),"--role",role,"--serve","--interval","60","--observe-only"
        ]
    names=[]
    for name,cmd in definitions.items():
        if name in status:
            report["observer_probes"]["supervisor_"+name]={
              "already_registered":True,"supervisor_status":status[name]}
            continue
        if any(" " in p or "'" in p or "\n" in p for p in cmd):
            report["observer_install"]="HOLD_UNSAFE_PROGRAM_ARGUMENT"
            return
        text=("[program:"+name+"]\ndirectory=/workspace/nox\n"+
              "command="+" ".join(cmd)+"\n"+
              "autostart=true\nautorestart=true\nstartsecs=8\nstartretries=3\n"+
              "stopasgroup=true\nkillasgroup=true\n"+
              "redirect_stderr=true\n"+
              "stdout_logfile=/workspace/nox/agent/out/"+name+".log\n"+
              "stdout_logfile_maxbytes=5MB\nstdout_logfile_backups=2\n")
        path=config_dir/(name+".conf")
        if path.exists():
            report["observer_probes"]["config_conflict_"+name]=True
            continue
        atomic_conf(path,text)
        names.append(name)
    if not names:
        report["observer_install"]="ALREADY_REGISTERED_OR_CONFLICT"
        return
    # Do not let a global supervisor update silently restart unrelated services.
    rr=run(["supervisorctl","reread"],timeout=15)
    changed=[x for x in rr.get("stdout_tail","").splitlines()
             if "changed" in x.lower() or "removed" in x.lower()]
    if rr["rc"]!=0 or changed:
        report["observer_install"]="HOLD_SUPERVISOR_OTHER_PENDING_CHANGES"
        return
    u=run(["supervisorctl","update"],timeout=45)
    report["observer_install"]="SOURCE_INSTALLED_NOT_E2E_VERIFIED" if u["rc"]==0 else "HOLD_SUPERVISOR_UPDATE_FAILED"
    report["supervisor_update"]=u

def atomic_conf(path,text):
    if not re.fullmatch(r"[a-z0-9_]+\.conf",path.name):raise ValueError("BAD_CONF_NAME")
    path.parent.mkdir(parents=True,exist_ok=True)
    import tempfile
    fd,tmp=tempfile.mkstemp(prefix=".nox-conf-",dir=str(path.parent))
    try:
        with os.fdopen(fd,"w") as f:
            f.write(text);f.flush();os.fsync(f.fileno())
        os.chmod(tmp,0o644);os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def lymph_installed_version(root,deploy,report):
    """Update only our own installed Lymph program while its pass lock is idle.

    Never set enabled=true while Supervisor might execute the older backup
    deletion implementation. A SOURCE-only cleanup may still run as a separate
    once task, but cannot activate a stale installed daemon.
    """
    src=deploy/"nox_lymph_daemon.py"
    installed=root/"ops/nox_lymph_daemon.py"
    if not installed.is_file():
        report["lymph_upgrade"]="HOLD_NOT_INSTALLED"
        return False
    try:
        raw_src=file_bytes(src,MAX_REPORT)
        raw_current=file_bytes(installed,MAX_REPORT)
    except (OSError,ValueError):
        report["lymph_upgrade"]="HOLD_INSTALL_PATH_UNTRUSTED"
        return False
    if hashlib.sha256(raw_current).hexdigest()==hashlib.sha256(raw_src).hexdigest():
        report["lymph_upgrade"]="CURRENT_CODE_IDENTICAL"
        return True
    pass_lock=root/"state/lymph.pass.lock"
    with pass_lock.open("a+") as lk:
        try:fcntl.flock(lk.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            report["lymph_upgrade"]="HOLD_ACTIVE_CLEANUP_PASS"
            return False
        installed.parent.mkdir(parents=True,exist_ok=True)
        import tempfile
        fd,tmp=tempfile.mkstemp(prefix=".nox-lymph-safe-",dir=str(installed.parent))
        try:
            with os.fdopen(fd,"wb") as w:
                w.write(raw_src);w.flush();os.fsync(w.fileno())
            os.chmod(tmp,0o644)
            os.replace(tmp,installed)
        finally:
            if os.path.exists(tmp):os.unlink(tmp)
        # Replacing the script file does not replace code inside a running
        # Python process. Restart precisely one known Supervisor program.
        check=run(["supervisorctl","status","nox_lymph"],timeout=12)
        if check["rc"]!=0 or "nox_lymph" not in check.get("stdout_tail",""):
            report["lymph_upgrade"]="HOLD_SUPERVISOR_PROGRAM_NOT_VERIFIED"
            return False
        rr=run(["supervisorctl","restart","nox_lymph"],timeout=45)
        report["lymph_upgrade"]="UPDATED_ONE_OWNER" if rr["rc"]==0 else "HOLD_RESTART_FAILED"
        return rr["rc"]==0

def lymph(root,deploy,report,enabled):
    if not enabled:
        report["lymph"]="PLAN_ONLY"
        return
    exe=sys.executable
    src=deploy/"nox_lymph_daemon.py"
    if not src.is_file():report["lymph"]="HOLD_DAEMON_MISSING";return
    dry=run([exe,"-I",str(src),"--once","--dry-run"],timeout=140)
    report["lymph_dry_run"]=dry
    if dry["rc"]!=0:report["lymph"]="HOLD_DRY_RUN_FAILED";return
    # Never activate the older installed daemon. A guarded upgrade is
    # necessary before enabling recurring cleanup.
    if not lymph_installed_version(root,deploy,report):
        report["lymph"]="HOLD_UPGRADE_REQUIRED";return
    cfgfile=root/"state/lymph.json"
    try:
        cfg=json.loads(file_bytes(cfgfile,MAX_REPORT)) if cfgfile.is_file() else {}
    except (OSError,ValueError,json.JSONDecodeError):
        report["lymph"]="HOLD_EXISTING_CONFIG_UNREADABLE";return
    if not isinstance(cfg,dict):report["lymph"]="HOLD_BAD_EXISTING_CONFIG";return
    cfg.update({"enabled":True,"tier1":True,"tier2":False,"tier3":True,
                "keep_reports":1000,"report_min_age_h":8760,
                "keep_backups":9999,"backup_min_age_h":8760,
                "period_s":180,"start_clean_pct":85,"target_pct":75,
                "hard_warn_pct":95,"require_full_proc_view":True})
    atomic_json(cfgfile,cfg)
    before=resources(root)
    l=run([exe,"-I",str(src),"--once"],timeout=165)
    after=resources(root)
    report["lymph_live"]={"run":l,"before_disk":before["disk"],
                           "after_disk":after["disk"]}
    report["lymph"]="LIVE_TIER1_REQUESTED_CHECK_REPORT" if l["rc"]==0 else "HOLD_LYMPH_RUN_FAILED"

def safe_download(root,deploy,models,report,enabled):
    report["staged"]=[]
    if not enabled:return
    byname={x["name"]:x for x in models}
    staging=[]
    for name in MICRO_NAMES:
        m=byname[name]
        st=model_presence(root,m)
        report["model_presence"][name]=st
        if st=="MISSING" and model_size_cap_ok(name,m):staging.append(name)
    # Never redownload when partial or symlink state is ambiguous.
    if not staging:
        report["downloads"]="NO_MISSING_ALLOWLISTED_MODEL"
        return
    used=0
    for name in staging:
        met=resources(root)
        disk=met["disk"];ram=met["ram"]
        if not (disk.get("state")=="MEASURED" and
                ram.get("state")=="MEASURED" and
                disk["free_gib"]>=20 and disk["free_pct"]>=10 and
                ram["free_gib"]>=18 and ram["headroom_pct"]>=15):
            report["staged"].append({"name":name,"state":"HOLD_CAPACITY_OR_UNOBSERVED"})
            continue
        if used>=2:
            report["staged"].append({"name":name,"state":"HOLD_PER_PATCH_DOWNLOAD_LIMIT"})
            continue
        env=dict(os.environ)
        env.update({"NOX_ROOT":str(root),"NOX_DOWNLOAD_ONLY":"1",
                    "NOX_PLACEMENT":"disk","NOX_LOAD_SERVE":"0",
                    "NOX_LOAD_WARM":"0","NOX_LOAD_GPU_TIER":"0",
                    "NOX_LOAD_HEAVY":"0","NOX_LOAD_FORCE":"0",
                    "NOX_DL_WORKERS":"1","NOX_DL_FILE_WORKERS":"1",
                    "NOX_DL_FLOOR_GB":"20","CUDA_VISIBLE_DEVICES":""})
        r=run(["bash",str(deploy/"load_all_models.sh"),"--only",name],
              timeout=190,env=env,cwd=root)
        used+=1
        st=model_presence(root,byname[name])
        marker=root/"state"/"model_shas"/(name+".json")
        integrity="UNVERIFIED"
        if marker.is_file():
            try:
                manifest=json.loads(file_bytes(marker,MAX_REPORT))
                integrity=str(manifest.get("integrity","UNKNOWN"))[:160]
            except (OSError,ValueError,json.JSONDecodeError):pass
        report["staged"].append({"name":name,"state":st,
            "loader_exit":r["rc"],"integrity":integrity,
            "status":"FILE_PRESENT_NOT_E2E" if st.startswith("WEIGHT") else "HOLD",
            "loader_log_tail":r.get("stdout_tail","")[-500:]})
    report["downloads"]="STAGING_ATTEMPTED_NOT_MODEL_ACCEPTANCE"

def receipt(root,result):
    path=root/"control_reports"/(REPORT+".json")
    atomic_json(path,result)
    return path

def main():
    a=argparse.ArgumentParser()
    a.add_argument("--mode",choices=("plan","apply"),default="plan")
    args=a.parse_args()
    root=Path(os.environ.get("NOX_ROOT","/workspace/nox")).resolve()
    repo=root/"control_repo"
    report={"schema":SCHEMA,"time":now(),"mode":args.mode,
            "status":"HOLD_NOT_VERIFIED","model_presence":{},
            "staged":[],"observer_probes":{},
            "model_inference_performed":False,"model_training_performed":False,
            "native_COMBANK_ACCEPTED":False,"K1_live_attested":False,
            "cleanup_scope":"LYMPH_TIER1_ONLY","retirement":RETIRE_ONLY}
    try:
        deploy,mm,micro,manifest,reg=preflight(root,repo)
        report["source_commit"]=run(["git","-C",str(repo),"rev-parse","HEAD"],12).get("stdout_tail","").strip()
        report["registered_models"]=len(mm)
        report["canonical_ids"]=len(reg["entries"])
        report["micro_roles"]=len(micro["roles"])
        report["before"]=resources(root)
        for m in mm:
            if m["name"] in MICRO_NAMES:report["model_presence"][m["name"]]=model_presence(root,m)
        if args.mode=="plan":
            report["status"]="READ_ONLY_PLAN_NO_DEPLOY"
            return
        root.joinpath("control_reports").mkdir(parents=True,exist_ok=True)
        root.joinpath("state").mkdir(parents=True,exist_ok=True)
        lk=open(root/"state/nox_megactivate_v12_7.lock","a+")
        try:fcntl.flock(lk.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise ValueError("HOLD_MEGAPATCH_ALREADY_RUNNING")
        if stop_marker(root):raise ValueError("HOLD_STOP_MARKER_ACTIVE")
        checked=[str(deploy/x) for x in
                 ("nox_lymph_daemon.py","nox_metacognition_v12.py",
                  "nox_identity_autoreg_v12.py","nox_autonomic_micro_v12.py")]
        compiletest=run([sys.executable,"-I","-m","py_compile",*checked],35)
        report["compile"]=compiletest
        if compiletest["rc"]!=0:raise ValueError("HOLD_SYNTAX_TEST_FAILED")
        # Give disk-space cleanup priority; never call disk_cleanup.sh --apply.
        lymph(root,deploy,report,True)
        report["after_cleanup"]=resources(root)
        # One typed policy for every micro role; it is a passive configuration,
        # not a false claim of native GPU broker activation.
        atomic_json(root/"state/nox_swap_policy_v12_7.json",
                    swap_policy(micro,mm))
        report["swap_policy"]="SOURCE_POLICY_WRITTEN_NOT_GPU_BROKER_ATTESTED"
        after=report["after_cleanup"]
        allowobs=(after["ram"].get("state")=="MEASURED" and
                  after["ram"].get("free_gib",0)>=2.5)
        observers(root,deploy,report,allowobs)
        safe_download(root,deploy,mm,report,True)
        report["after"]=resources(root)
        report["status"]="PARTIAL_APPLIED_SOURCE_ONLY_NEEDS_K1_E2E"
    except (OSError,ValueError,TypeError,json.JSONDecodeError) as e:
        report["status"]="HOLD"
        report["error"]=type(e).__name__+":"+clean_text(str(e))
    finally:
        # Even a failed activation reports what actually occurred.
        try:
            if args.mode=="apply" and root==Path("/workspace/nox") and (root/"control_reports").is_dir():
                receipt(root,report)
        except (OSError,ValueError):
            pass
        print(json.dumps({k:v for k,v in report.items()
                          if k in ("schema","status","error","lymph","downloads",
                                   "observer_install","swap_policy","source_commit")},
                         ensure_ascii=False,sort_keys=True),flush=True)
    return 0 if report["status"].startswith(("READ_ONLY_PLAN","PARTIAL_APPLIED")) else 2

if __name__=="__main__":
    sys.exit(main())
