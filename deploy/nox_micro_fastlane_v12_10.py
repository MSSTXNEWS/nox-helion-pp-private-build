#!/usr/bin/env python3
"""NOX K1: exact four-micro-model download plus narrow CPU integration.
Express: no test suites, training, reboot, legacy model deletion, S03/queue or GPU writes.
"""
from __future__ import annotations
import argparse, datetime as dt, fcntl, hashlib, json, os, signal, socket
import stat, subprocess, sys, tempfile, re
from pathlib import Path
from urllib.request import urlopen

ROOT=Path("/workspace/nox"); DEPLOY=ROOT/"control_repo/deploy"
STATE=ROOT/"state"; REP=ROOT/"control_reports"
OUT=REP/"NOX_MICRO_FAST_V12_10.json"
ROUTES=STATE/"nox_micro_routes_v12_10.json"
STOP=("STOP","STOP_ALL","stop.active","stop_global","NOX_STOP","owner_stop.active")
WANTED=(
 ("DL-001","MIC-009","MOD-046","silero-vad","models/voice/silero-vad"),
 ("DL-002","MIC-010","MOD-072","coderankembed-gguf","models/memory/coderankembed-gguf"),
 ("DL-003","MIC-011","MOD-080","dinov2-small","models/vision/dinov2-small"),
 ("DL-004","MIC-013","MOD-019","qwen3-reranker-0.6b","models/memory/qwen3-reranker-0.6b"),
)
class Hold(Exception):pass
def now():return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
def stop():
    if not STATE.is_dir() or STATE.is_symlink():raise Hold("HOLD_NO_OWNER_STATE")
    active=[n for n in STOP if (STATE/n).exists()]
    if active:raise Hold("HOLD_ACTIVE_STOP_"+",".join(active))
def readjson(p):
    if p.is_symlink() or p.stat().st_size>3500000:raise Hold("HOLD_SOURCE_PATH")
    return json.loads(p.read_bytes())
def write(p,v):
    if not p.parent.is_dir() or p.parent.is_symlink() or p.is_symlink():
        raise Hold("HOLD_REPORT_DIRECTORY")
    fd,temp=tempfile.mkstemp(prefix=".nox-mini-",dir=str(p.parent))
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(v,f,ensure_ascii=False,sort_keys=True,allow_nan=False)
            f.write("\n");f.flush();os.fsync(f.fileno())
        os.chmod(temp,0o600);os.replace(temp,p)
    finally:
        if os.path.exists(temp):os.unlink(temp)
def cmd(argv,timeout=45,env=None):
    proc=None
    try:
        proc=subprocess.Popen(argv,cwd=str(ROOT),env=env,stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,
            encoding="utf-8",errors="replace",start_new_session=True)
        try:
            stdout,_=proc.communicate(timeout=timeout)
            return {"rc":proc.returncode,"tail":stdout[-800:]}
        except subprocess.TimeoutExpired:
            try:os.killpg(proc.pid,signal.SIGKILL)
            except OSError:pass
            try:proc.communicate(timeout=6)
            except Exception:pass
            return {"rc":124,"tail":"HOLD_TIMEOUT"}
    except OSError as e:return {"rc":125,"tail":type(e).__name__}
def resources():
    st=os.statvfs(str(ROOT)); free=st.f_bavail*st.f_frsize/2**30
    mem=None
    try:
        b=Path("/sys/fs/cgroup")
        m=(b/"memory.max").read_text().strip()
        n=int((b/"memory.current").read_text())
        if m.isdecimal():mem=max(0,(int(m)-n)/2**30)
    except (OSError,ValueError):pass
    return {"disk_free_gib":round(free,2),"ram_headroom_gib":
            round(mem,2) if mem is not None else None}
def preflight():
    stop()
    if ROOT.resolve()!=Path("/workspace/nox") or not (ROOT/"control_repo/.git").is_dir():
        raise Hold("HOLD_NOT_K1")
    if REP.is_symlink() or not REP.is_dir():raise Hold("HOLD_NO_REPORTS")
    m=readjson(DEPLOY/"model_map.json")
    micro=readjson(DEPLOY/"nox_micro_runtime_policy_v12_6.json")
    dl=readjson(DEPLOY/"nox_model_printpatch_manifest_v12_6.json")
    if len(m)!=91 or len(micro.get("roles",[]))!=28:raise Hold("HOLD_MODEL_REGISTRY_CHANGED")
    if micro.get("source_model_map_blob_sha")!="f45b6bed31d3008762f4539ae68acc06b62f465f":
        raise Hold("HOLD_MODEL_MAP_REVISION")
    by={x["name"]:x for x in m}; d={x["id"]:x for x in dl["download_plan"]}
    roles={x["id"]:x for x in micro["roles"]}
    for did,mid,mod,name,path in WANTED:
        a,b,c=by.get(name),d.get(did),roles.get(mid)
        if not a or not b or not c or (a["path"]!=path or
            b["name"]!=name or b["mod_id"]!=mod or
            name not in c.get("model_names",[]) or
            not b["staged_download_eligible"] or a.get("tier")!="cpu"):
            raise Hold("HOLD_MICRO_MODEL_BINDING_"+did)
    return by
def files(rel):
    p=ROOT/rel
    if p.is_symlink():return {"status":"HOLD_SYMLINK"}
    if not p.is_dir():return {"status":"MISSING"}
    names=[];total=0;shards={}
    for base,ds,fs in os.walk(p,followlinks=False):
        depth=len(Path(base).relative_to(p).parts)
        ds[:]=[d for d in ds if not (Path(base)/d).is_symlink()] if depth<5 else []
        for f in fs:
            q=Path(base)/f
            if q.is_symlink():return {"status":"HOLD_SYMLINK_INSIDE_MODEL"}
            if f.endswith((".incomplete",".part")):return {"status":"HOLD_DOWNLOAD_INCOMPLETE"}
            if q.suffix.lower() not in (".gguf",".onnx",".safetensors",".pt",".bin"):continue
            n=q.stat().st_size
            if n<=0:return {"status":"HOLD_EMPTY_WEIGHT"}
            total+=n;names.append(str(q.relative_to(p)))
            m=re.search(r"-(\d+)-of-(\d+)",f)
            if m:
                key=(str(q.parent),re.sub(r"-\d+-of-\d+","",f),m.group(2))
                shards.setdefault(key,set()).add(int(m.group(1)))
            if len(names)>200:return {"status":"HOLD_SCAN_LIMIT"}
    if any(len(part)<int(key[2]) for key,part in shards.items()):
        return {"status":"HOLD_INCOMPLETE_SHARDS"}
    return {"status":"WEIGHTS_PRESENT_SHA_NOT_ATTESTED" if names else "NO_WEIGHTS",
            "bytes":total,"files":names[:10]}

def independent_integrity(name):
    """Rehash each actual weight; do not trust a string inside model_shas JSON."""
    proof=DEPLOY/"nox_micro_weight_proof_v12_10.py"
    if not proof.is_file() or proof.is_symlink():
        return "HOLD_WEIGHT_PROOF_CODE_MISSING"
    result=cmd([sys.executable,"-I","-B",str(proof),"--verify",name],165)
    if result["rc"]!=0:
        return "HOLD_WEIGHT_PROOF_REHASH_FAILED"
    try:
        obj=json.loads(result["tail"])
        if (obj.get("schema")=="nox.micro.weight-proof.v12.10"
            and obj.get("model")==name
            and obj.get("status")=="SHA_INDEPENDENTLY_CROSSCHECKED"
            and obj.get("weight_file_count",0)>0
            and obj.get("bytes_hashed",0)>0):
            return "SHA_INDEPENDENTLY_CROSSCHECKED"
    except (ValueError,TypeError,AttributeError):
        pass
    return "HOLD_WEIGHT_PROOF_UNTRUSTED_RESULT"
def download():
    r=resources()
    if r["disk_free_gib"]<43:return {"state":"HOLD_DISK_MICRO_FLOOR","resources":r}
    if r["ram_headroom_gib"] is None or r["ram_headroom_gib"]<2:
        return {"state":"HOLD_CGROUP_RAM","resources":r}
    env=dict(os.environ);env.update({
       "NOX_ROOT":str(ROOT),"NOX_DOWNLOAD_ONLY":"1","NOX_PLACEMENT":"disk",
       "NOX_LOAD_SERVE":"0","NOX_LOAD_WARM":"0","NOX_LOAD_GPU_TIER":"0",
       "NOX_LOAD_HEAVY":"0","NOX_LOAD_FORCE":"0",
       "NOX_DL_WORKERS":"2","NOX_DL_FILE_WORKERS":"1",
       "NOX_DL_FLOOR_GB":"40","CUDA_VISIBLE_DEVICES":"",
       "NOX_LOAD_UPDATE_DOC":"0","NOX_RAM_HEADROOM_GB":"16"})
    argv=["bash",str(DEPLOY/"load_all_models.sh")]
    for x in WANTED:argv.extend(("--only",x[3]))
    return cmd(argv,600,env)
def supstat():
    try:
        p=subprocess.run(["supervisorctl","status"],timeout=9,
             text=True,capture_output=True,check=False)
        if p.returncode:return {}
        return {x[0]:x[1] for l in p.stdout.splitlines()
                if len(x:=l.split())>=2}
    except (OSError,subprocess.TimeoutExpired):return {}
def health(port):
    try:
        with urlopen("http://127.0.0.1:%s/health"%port,timeout=2) as res:
            return res.status==200
    except Exception:return False
def service(name,port,model,role):
    program="nox_cpu_"+name;states=supstat()
    if program in states:return {"state":"EXISTING_SERVICE_UNCHANGED",
                                  "supervisor":states[program],"health":health(port)}
    if os.geteuid()!=0 or not states:
        return {"state":"HOLD_NO_SUPERVISOR_ROOT"}
    confdir=Path("/etc/supervisor/conf.d")
    if not confdir.is_dir() or confdir.is_symlink():return {"state":"HOLD_SUPERVISOR_DIR"}
    conf=confdir/(program+".conf")
    if conf.exists():return {"state":"HOLD_EXISTING_CONFIG"}
    if health(port):return {"state":"HOLD_PORT_USED_UNOWNED"}
    sock=socket.socket()
    try:
        if sock.connect_ex(("127.0.0.1",port))==0:return {"state":"HOLD_PORT_IN_USE"}
    finally:sock.close()
    if not model.is_file() or model.is_symlink():return {"state":"HOLD_WEIGHT_MISSING"}
    if name=="code_embed":
        exe=ROOT/"bin/llama-server"
        if not exe.is_file() or not os.access(exe,os.X_OK):
            return {"state":"HOLD_LLAMA_SERVER_MISSING"}
        line=f"{exe} -m {model} --host 127.0.0.1 --port {port} -ngl 0 -t 2 -c 1024 --parallel 1 --embeddings"
    elif name=="vad":
        py=ROOT/"venv/bin/python"
        if not py.is_file():py=Path(sys.executable)
        dep=cmd([str(py),"-c","import onnxruntime,numpy"],9)
        if dep["rc"]:return {"state":"HOLD_ONNX_DEPENDENCY"}
        src=DEPLOY/"cpu_serve/onnx_role.py"
        if not src.is_file():return {"state":"HOLD_ONNX_ADAPTER_MISSING"}
        line=f"{py} -I {src} --role infer --model {model} --port {port} --threads 1"
    else:return {"state":"HOLD_UNSUPPORTED_SERVICE"}
    if any(c in line for c in ("'",chr(10),";","$",chr(96))):
        return {"state":"HOLD_COMMAND_CHARACTER"}
    out=ROOT/"agent/out"
    if not out.is_dir() or out.is_symlink():return {"state":"HOLD_LOG_DIR"}
    config=(f"[program:{program}]\ncommand={line}\n"+
            "directory=/workspace/nox\n"+
            "environment=CUDA_VISIBLE_DEVICES=\"\",OMP_NUM_THREADS=\"2\"\n"+
            "autostart=true\nautorestart=true\nstartsecs=4\nstartretries=2\n"+
            "stopasgroup=true\nkillasgroup=true\n"+
            f"stdout_logfile=/workspace/nox/agent/out/{program}.log\n"+
            "stdout_logfile_maxbytes=4MB\nstdout_logfile_backups=2\n")
    stop()
    fd=os.open(str(conf),os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o644)
    with os.fdopen(fd,"w") as f:
        f.write(config);f.flush();os.fsync(f.fileno())
    rr=cmd(["supervisorctl","reread"],15)
    if rr["rc"] or "changed" in rr["tail"].lower() or "removed" in rr["tail"].lower():
        return {"state":"HOLD_OTHER_SUPERVISOR_PENDING"}
    u=cmd(["supervisorctl","update",program],30)
    if u["rc"]:return {"state":"HOLD_CPU_PROGRAM_REGISTRATION"}
    if supstat().get(program)=="STOPPED":cmd(["supervisorctl","start",program],30)
    return {"state":"NEW_CPU_PROGRAM_REGISTERED_NOT_INFERENCE_ATTESTED",
            "supervisor":supstat().get(program),"health":health(port),"role_id":role}
def main():
    p=argparse.ArgumentParser();p.add_argument("--apply",action="store_true",required=True);p.parse_args()
    report={"schema":"nox.micro.fastlane.v12.10","started":now(),
     "status":"HOLD","test_suites_executed":0,"training_started":False,
     "model_inference_performed":False,"gpu_weights_changed":False,
     "old_models_deleted":0,"OS_rebooted":False,"native_COMBANK_accepted":False,"roles":{}}
    try:
        preflight()
        with (STATE/"nox_micro_fast_v12_10.lock").open("a+") as lk:
            try:fcntl.flock(lk.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:raise Hold("HOLD_MICRO_ALREADY_RUNNING")
            report["resources_before"]=resources()
            for did,mid,mod,name,path in WANTED:
                report["roles"][mid]={"DL":did,"MOD":mod,"name":name,
                                       "before":files(path)}
            write(OUT,report)
            if any(row["before"]["status"]!="WEIGHTS_PRESENT_SHA_NOT_ATTESTED"
                   for row in report["roles"].values()):
                report["loader"]=download()
            else:report["loader"]={"state":"ALREADY_PRESENT_NO_DOWNLOAD"}
            stop()
            if isinstance(report["loader"],dict) and report["loader"].get("rc",0)!=0:
                report["download_error"]="DOWNLOADER_NONZERO_OR_TIMED_OUT"
            route=[]
            for did,mid,mod,name,path in WANTED:
                w=files(path)
                row=report["roles"][mid];row["after"]=w
                integ=independent_integrity(name)
                row["integrity"]=integ
                x={"role_id":mid,"model_id":mod,"download_id":did,"model":name,
                   "path":path,"weights_present":w["status"]=="WEIGHTS_PRESENT_SHA_NOT_ATTESTED",
                   "sha_independent":integ=="SHA_INDEPENDENTLY_CROSSCHECKED",
                   "accepted_inference":False,"device":"CPU",
                   "mode":"ON_DEMAND_SOURCE_REGISTERED"}
                if x["weights_present"] and x["sha_independent"] and name=="coderankembed-gguf":
                    d=ROOT/path
                    gguf=next((z for z in d.rglob("*") if z.is_file() and
                       not z.is_symlink() and z.suffix.lower()==".gguf"),None)
                    if gguf:x["service"]=service("code_embed",8307,gguf,mid)
                elif x["weights_present"] and x["sha_independent"] and name=="silero-vad":
                    onnx=ROOT/path/"onnx/model.onnx"
                    if onnx.is_file():x["service"]=service("vad",8309,onnx,mid)
                else:
                    x["service"]={"state":"HOLD_UNVERIFIED_SHA_OR_ON_DEMAND_ADAPTER",
                        "integrity":integ}
                row["service"]=x["service"];route.append(x);write(OUT,report)
            write(ROUTES,{"schema":"nox.micro.routes.v12.10",
                 "status":"DERIVED_NOT_GPU_OR_S03_OWNER","created":now(),"routes":route})
            if report.get("download_error") or not all(
                 row["after"]["status"]=="WEIGHTS_PRESENT_SHA_NOT_ATTESTED"
                 for row in report["roles"].values()):
                report["status"]="PARTIAL_MICRO_STAGE_HOLD_MISSING_OR_INCOMPLETE"
            else:
                report["status"]="EXPRESS_MINI_STAGE_AND_CPU_CONNECT_ATTEMPTED_NATIVE_E2E_UNVERIFIED"
            report["resources_after"]=resources();report["completed"]=now();write(OUT,report)
            print(json.dumps({"schema":report["schema"],"status":report["status"],
                  "loader":report["loader"],"services":
                  {key:v["service"]["state"] for key,v in report["roles"].items()},
                  "receipt":str(OUT)},ensure_ascii=False),flush=True)
            return 0
    except Exception as e:
        report["status"]="HOLD";report["reason"]=str(e)[:150] if isinstance(e,Hold) else type(e).__name__
        report["completed"]=now()
        try:write(OUT,report)
        except Exception:pass
        print(json.dumps({"schema":report["schema"],"status":"HOLD",
             "reason":report["reason"]},ensure_ascii=False),flush=True)
        return 75
if __name__=="__main__":sys.exit(main())
