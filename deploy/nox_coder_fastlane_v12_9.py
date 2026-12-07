#!/usr/bin/env python3
"""NOX coder fastlane v12.9: one source-grounded inference route and pinned fallback.
IDs reused from the canonical SuperCode passport, no new roles or task owner.
K1 activity is an attempt, not a production COMBANK result.
"""
from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import pwd
import re
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
import time
import urllib.request
import urllib.error

ROOT=Path("/workspace/nox")
CHECKOUT=ROOT/"control_repo"
DEPLOY=CHECKOUT/"deploy"
STATE=ROOT/"state"
REPORTS=ROOT/"control_reports"
REPORT=REPORTS/"nox_coder_fastlane_v12_9.json"
LOCK=STATE/"nox_coder_fastlane_v12_9.lock"
SCHEMA="nox.coder.fastlane.v12.9"
MAP=DEPLOY/"model_map.json"
REG=DEPLOY/"nox_supercode_v12_contract.json"
STOP=("STOP","STOP_ALL","stop.active","stop_global","NOX_STOP","owner_stop.active")
BINDING=STATE/"nox_owner_auto15_binding.json"
OWNER=ROOT/"ops/nox_native_owner_port_v12.py"
MODEL_ID="MOD-029"
MAIN_ID="MOD-004"
MODEL_NAME="Qwen2.5-Coder-1.5B-Instruct-Q4_K_M.gguf"
REMOTE="https://huggingface.co/bartowski/Qwen2.5-Coder-1.5B-Instruct-GGUF/resolve/main/"+MODEL_NAME
MODEL_SHA="f530705d447660a4336c329981af164b471b60b974b1d808d57e8ec9fe23b239"
DOWNLOAD_MAX_BYTES=1_100_000_000
TARGET=ROOT/"models/spec/coder-1.5b"/MODEL_NAME
FALLBACK_SERVICE="nox_coder_mod029_v12_9"
FALLBACK_PORT=8833
ROUTE_PORTS=(8813,8832,FALLBACK_PORT)
CONTRACT={"main_model":"MOD-004","backup_model":"MOD-029",
 "coder_roles":["CODER-01","CODER-02","CODER-03"],
 "logical_roles":["ROL-037","ROL-038","ROL-039","ROL-040"],
 "auto_slots":[f"AUTO-{i:02d}" for i in range(1,16)]}
class Hold(Exception):
    pass

def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat()

def atomic(path,value):
    if path.is_symlink() or path.parent.is_symlink() or not path.parent.is_dir():
        raise Hold("HOLD_REPORT_DESTINATION")
    fd,temp=tempfile.mkstemp(prefix=".noxcoder-",dir=str(path.parent))
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as file:
            json.dump(value,file,sort_keys=True,ensure_ascii=False,allow_nan=False,
                      separators=(",",":"))
            file.write("\n");file.flush();os.fsync(file.fileno())
        os.chmod(temp,0o600);os.replace(temp,path)
    finally:
        if os.path.exists(temp):os.unlink(temp)

def regular(path,maximum):
    if path.is_symlink():raise Hold("HOLD_SYMLINK_"+path.name)
    fd=os.open(str(path),os.O_RDONLY|getattr(os,"O_NOFOLLOW",0))
    with os.fdopen(fd,"rb") as f:
        info=os.fstat(f.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size>maximum:
            raise Hold("HOLD_FILE_SIZE_OR_TYPE")
        result=f.read(maximum+1)
    if len(result)>maximum:raise Hold("HOLD_FILE_OVERSIZED")
    return result

def locked():
    if LOCK.is_symlink():raise Hold("HOLD_LOCK_SYMLINK")
    fd=os.open(str(LOCK),os.O_RDWR|os.O_CREAT|getattr(os,"O_NOFOLLOW",0),0o600)
    fp=os.fdopen(fd,"a+")
    try:fcntl.flock(fp,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:
        fp.close();raise Hold("HOLD_ACTIVE_CODER_FASTLANE")
    return fp

def headroom_gib():
    vals=[]
    try:
        cg=Path("/sys/fs/cgroup")
        limit=(cg/"memory.max").read_text().strip()
        usage=int((cg/"memory.current").read_text().strip())
        if limit!="max":vals.append(max(0,(int(limit)-usage)/2**30))
    except (OSError,ValueError):pass
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                vals.append(int(line.split()[1])*1024/2**30)
                break
    except (OSError,ValueError,IndexError):pass
    return min(vals) if vals else None

def disk_gib():
    return shutil.disk_usage(ROOT).free/2**30

def stop_marker():
    for name in STOP:
        if (STATE/name).exists():return "HOLD_STOP_MARKER_"+name
    return None

def readjson(path,maximum=4000000):
    try:return json.loads(regular(path,maximum))
    except (OSError,ValueError,TypeError,UnicodeError,Hold):return None

def verify_registry():
    reg=readjson(REG)
    rows=readjson(MAP)
    if type(reg) is not dict or type(rows) is not list:
        raise Hold("HOLD_CANONICAL_REGISTRY_OR_MODEL_MAP")
    if len(rows)!=91 or len(reg.get("entries",[]))<4498:
        raise Hold("HOLD_CANONICAL_REGISTRY_DRIFT")
    entries=reg["entries"]
    for eid in [MAIN_ID,MODEL_ID,*CONTRACT["coder_roles"],*CONTRACT["logical_roles"],*CONTRACT["auto_slots"]]:
        if sum(1 for x in entries if x.get("id")==eid)!=1:
            raise Hold("HOLD_CANONICAL_ID_"+eid)
    byname={x.get("name"):x for x in rows if type(x) is dict}
    main=byname.get("coder-30b");backup=byname.get("coder-1.5b")
    if (type(main) is not dict or main.get("repo")!="unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF"
        or main.get("path")!="models/agents/qwen3coder30b"
        or type(backup) is not dict
        or backup.get("repo")!="bartowski/Qwen2.5-Coder-1.5B-Instruct-GGUF"
        or backup.get("path")!="models/spec/coder-1.5b"):
        raise Hold("HOLD_CANONICAL_MODEL_IDENTITY")
    return {"main":MAIN_ID,"backup":MODEL_ID,
            "coding_roles":CONTRACT["coder_roles"],
            "universal_worker_ids_preserved":15,
            "separate_models_not_copied":True}

def no_proxy_http(port,method="GET",path="/v1/models",payload=None,timeout=5):
    url="http://127.0.0.1:"+str(port)+path
    req=urllib.request.Request(url,data=payload,method=method,
        headers={"Content-Type":"application/json"})
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req,timeout=timeout) as response:
            if response.status!=200:return {"status":"HTTP_"+str(response.status)}
            data=response.read(32769)
            if len(data)>32768:return {"status":"HOLD_HTTP_OVERSIZED"}
            try:result=json.loads(data)
            except ValueError:return {"status":"HOLD_HTTP_NOT_JSON"}
            return {"status":"HTTP_200","json":result}
    except (urllib.error.HTTPError,urllib.error.URLError,TimeoutError,OSError) as exc:
        return {"status":"UNREACHABLE","error_type":type(exc).__name__}

def model_id(port):
    result=no_proxy_http(port)
    if result.get("status")!="HTTP_200":
        return {"port":port,"status":result.get("status")}
    blob=result.get("json")
    if type(blob) is not dict:return {"port":port,"status":"HOLD_SCHEMA"}
    candidates=blob.get("data") or blob.get("models") or []
    if type(candidates) is not list:return {"port":port,"status":"HOLD_SCHEMA"}
    names=[]
    for rec in candidates[:20]:
        if type(rec) is not dict:continue
        model=rec.get("id") or rec.get("model") or rec.get("name")
        if type(model) is str and model: names.append(model[:160])
    return {"port":port,"status":"MODEL_INDEX_RESPONDED" if names else "HOLD_MODEL_INDEX_EMPTY",
            "model_ids":names[:8]}

def is_coder(name,kind):
    low=name.lower()
    return bool(re.search(r"(?:qwen3|qwen.?3)[-_. ]?coder|coder[-_. ]?30b",low)) if kind==MAIN_ID else (
        "coder" in low and ("1.5b" in low or "1_5b" in low or "mod-029" in low))

def select(probes):
    byport={x["port"]:x for x in probes}
    main=byport.get(8813,{})
    for name in main.get("model_ids",[]):
        if is_coder(name,MAIN_ID):
            return {"id":MAIN_ID,"role":"code","port":8813,"model":name,
                    "index_only":True,"native_inference_verified":False}
    for port in (8832,FALLBACK_PORT):
        p=byport.get(port,{})
        for name in p.get("model_ids",[]):
            if is_coder(name,MODEL_ID):
                return {"id":MODEL_ID,"role":"code","port":port,
                        "model":name,"index_only":True,
                        "native_inference_verified":False}
    return None

def authorized_probe():
    reason=stop_marker()
    if reason:raise Hold(reason)
    b=readjson(BINDING,32768)
    if type(b) is not dict or b.get("approved") is not True or b.get("schema")!="nox.owner-auto15-binding.v12":
        raise Hold("HOLD_NATIVE_STOP_OWNER_NOT_BOUND")
    try:
        source=regular(OWNER,1024*1024)
        if b.get("owner_port_sha256")!=hashlib.sha256(source).hexdigest():
            raise Hold("HOLD_NATIVE_OWNER_SHA")
        if OWNER.stat().st_mode&0o022 or BINDING.stat().st_mode&0o022:
            raise Hold("HOLD_NATIVE_OWNER_PERMISSIONS")
        sp=importlib.util.spec_from_file_location("nox_coder_fastlane_owner",str(OWNER))
        if sp is None or sp.loader is None:raise Hold("HOLD_NATIVE_OWNER_IMPORT")
        mod=importlib.util.module_from_spec(sp);sp.loader.exec_module(mod)
        factory=getattr(mod,"create_owner_port",None)
        if not callable(factory):raise Hold("HOLD_NATIVE_OWNER_FACTORY")
        port=factory()
        snap=port.read_attested_snapshot()
    except (OSError,ImportError,AttributeError,TypeError):
        raise Hold("HOLD_NATIVE_OWNER_UNAVAILABLE")
    if type(snap) is not dict or snap.get("schema")!="nox.owner-auto15.v12":
        raise Hold("HOLD_NATIVE_STOP_SCHEMA")
    for flag in ("native_attested","stop_healthy","owner_cas_healthy"):
        if snap.get(flag) is not True:raise Hold("HOLD_NATIVE_"+flag.upper())
    if snap.get("stop_active") is not False:
        raise Hold("HOLD_NATIVE_STOP_ACTIVE")
    age=snap.get("sample_age_s")
    if type(age) not in (int,float) or not math.isfinite(age) or age<0 or age>30:
        raise Hold("HOLD_NATIVE_STOP_STALE")
    if snap.get("chat_state")!="IDLE" or type(snap.get("chat_idle_stable_pulses")) is not int or snap["chat_idle_stable_pulses"]<3:
        raise Hold("HOLD_CHAT_PRIORITY")
    for k in ("cpu_pct","gpu_pct"):
        value=snap.get(k)
        if type(value) not in (int,float) or not math.isfinite(value) or value>=75 or value<0:
            raise Hold("HOLD_COMPUTE_PRIORITY_"+k)
    return True

def bounded_inference(selected):
    authorized_probe()
    body=json.dumps({"model":selected["model"],
        "messages":[{"role":"system","content":"Return only a short string."},
                    {"role":"user","content":"Return CODE_READY exactly."}],
        "max_tokens":20,"temperature":0,"stream":False}).encode()
    response=no_proxy_http(selected["port"],"POST","/v1/chat/completions",body,timeout=25)
    if response.get("status")!="HTTP_200":return "HOLD_POST_"+response.get("status","UNKNOWN")
    try:
        data=response["json"];answer=data["choices"][0]["message"]["content"]
    except (KeyError,IndexError,TypeError):return "HOLD_POST_SCHEMA"
    if type(answer) is not str or not answer.strip():return "HOLD_POST_EMPTY"
    if answer.strip()!="CODE_READY":return "HOLD_POST_SEMANTIC_MISMATCH"
    return "MODEL_POST_INFERENCE_CONFIRMED"

def backup_file():
    parent=TARGET.parent
    if parent.is_symlink():raise Hold("HOLD_MODEL_DIRECTORY_SYMLINK")
    if not parent.exists():return "MISSING"
    if not parent.is_dir():raise Hold("HOLD_MODEL_DIRECTORY_INVALID")
    if TARGET.is_symlink():raise Hold("HOLD_MODEL_SYMLINK")
    existing=[p for p in parent.iterdir() if p.is_file() and p.suffix.lower() in (".gguf",".part",".tmp",".incomplete")]
    if TARGET.exists():
        digest=hashlib.sha256()
        with TARGET.open("rb") as file:
            for buf in iter(lambda:file.read(1024*1024),b""):digest.update(buf)
        if digest.hexdigest()!=MODEL_SHA:raise Hold("HOLD_EXISTING_MODEL_SHA")
        return "EXACT_PINNED_FILE_PRESENT"
    if existing:raise Hold("HOLD_OTHER_OR_PARTIAL_BACKUP_PRESENT")
    return "MISSING"

def download_backup():
    if stop_marker():raise Hold("HOLD_STOP_MARKER_ACTIVE")
    free=disk_gib();ram=headroom_gib()
    if free<8 or ram is None or ram<2:
        raise Hold("HOLD_DOWNLOAD_DISK_OR_RAM_RESERVE")
    for lk in ("sequence.lock","download_all.lock","cleanup_detail.lock"):
        path=STATE/lk
        if path.is_symlink():raise Hold("HOLD_DOWNLOAD_LOCK_SYMLINK")
        if path.is_file():
            fd=os.open(str(path),os.O_RDWR|getattr(os,"O_NOFOLLOW",0))
            try:
                fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
                fcntl.flock(fd,fcntl.LOCK_UN)
            except BlockingIOError:
                os.close(fd);raise Hold("HOLD_INCUMBENT_DOWNLOAD_IN_PROGRESS")
            os.close(fd)
    # Keep only newly created directories traversable by the approved
    # unprivileged llama-server account. Do not chmod existing owner dirs.
    for directory in (ROOT/"models",ROOT/"models/spec",TARGET.parent):
        if directory.is_symlink():raise Hold("HOLD_MODEL_PATH_SYMLINK")
        if directory.exists():
            if not directory.is_dir():raise Hold("HOLD_MODEL_PATH_NOT_DIRECTORY")
        else:
            directory.mkdir(mode=0o755)
            os.chmod(directory,0o755)
    fd,temp=tempfile.mkstemp(prefix=".nox-mod029-",suffix=".part",dir=str(TARGET.parent))
    digest=hashlib.sha256();length=0;started=time.monotonic()
    try:
        request=urllib.request.Request(REMOTE,headers={"User-Agent":"NOX-Coder-Pinned-1.0"})
        with urllib.request.urlopen(request,timeout=25) as source,os.fdopen(fd,"wb") as target:
            for chunk in iter(lambda:source.read(1024*1024),b""):
                length+=len(chunk)
                if (length>DOWNLOAD_MAX_BYTES or time.monotonic()-started>560 or
                        shutil.disk_usage(ROOT).free<5.4*2**30):
                    raise Hold("HOLD_DOWNLOAD_LIMIT_OR_RESERVE")
                target.write(chunk);digest.update(chunk)
            target.flush();os.fsync(target.fileno())
        if length<900_000_000 or digest.hexdigest()!=MODEL_SHA:
            raise Hold("HOLD_DOWNLOAD_SHA_OR_SIZE_MISMATCH")
        if TARGET.exists():raise Hold("HOLD_TARGET_APPEARED_DURING_DOWNLOAD")
        os.chmod(temp,0o644)
        os.replace(temp,TARGET)
        return {"status":"DOWNLOADED_SHA256_VERIFIED","bytes":length,
                "sha256":MODEL_SHA,"model_id":MODEL_ID}
    finally:
        if os.path.exists(temp):os.unlink(temp)

def port_in_use(port):
    with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as s:
        s.settimeout(1)
        return s.connect_ex(("127.0.0.1",port))==0

def launch_backup():
    authorized_probe()
    if headroom_gib() is None or headroom_gib()<3:
        raise Hold("HOLD_CPU_MODEL_RAM_RESERVE")
    if disk_gib()<5.2:raise Hold("HOLD_CPU_MODEL_DISK_RESERVE")
    if os.geteuid()!=0:raise Hold("HOLD_SUPERVISOR_INSTALL_REQUIRES_ROOT")
    if port_in_use(FALLBACK_PORT):raise Hold("HOLD_UNKNOWN_LISTENER_8833")
    candidates=[Path("/workspace/nox/llama.cpp/build/bin/llama-server"),
        Path("/workspace/nox/bin/llama-server"),Path("/usr/local/bin/llama-server")]
    which=shutil.which("llama-server")
    if which:candidates.append(Path(which))
    exe=next((x for x in candidates if x.is_file() and os.access(x,os.X_OK) and not x.is_symlink()),None)
    if exe is None:raise Hold("HOLD_NO_EXISTING_LLAMA_SERVER")
    try:user=pwd.getpwnam("nox")
    except KeyError:raise Hold("HOLD_NO_UNPRIVILEGED_NOX_ACCOUNT")
    if user.pw_uid==0:raise Hold("HOLD_NO_UNPRIVILEGED_NOX_ACCOUNT")
    # Never run model inference as root or via inaccessible files.
    for part in (ROOT,ROOT/"models",ROOT/"models/spec",TARGET.parent):
        if not (part.stat().st_mode & stat.S_IXOTH):
            raise Hold("HOLD_MODEL_PATH_NOT_TRAVERSABLE_FOR_SERVICE")
    if not (TARGET.stat().st_mode & stat.S_IROTH):
        raise Hold("HOLD_MODEL_NOT_READABLE_FOR_SERVICE")
    config=Path("/etc/supervisor/conf.d")/(FALLBACK_SERVICE+".conf")
    if config.parent.is_symlink() or not config.parent.is_dir():
        raise Hold("HOLD_SUPERVISOR_CONFIG_DIRECTORY")
    if config.exists() or config.is_symlink():raise Hold("HOLD_EXISTING_CODER_CONFIG")
    logs=ROOT/"logs"
    if not logs.is_dir() or logs.is_symlink():raise Hold("HOLD_NO_LOG_DIRECTORY")
    command=(f"[program:{FALLBACK_SERVICE}]\n"
        f"command={exe} --model {TARGET} --host 127.0.0.1 --port {FALLBACK_PORT} "
        "--ctx-size 2048 --threads 2 --parallel 1 --n-gpu-layers 0 "
        "--alias Qwen2.5-Coder-1.5B-Instruct\n"
        f"directory={ROOT}\nuser=nox\n"
        "autostart=true\nautorestart=true\nstartsecs=4\nstartretries=2\n"
        "stopsignal=TERM\nstopasgroup=true\nkillasgroup=true\nstopwaitsecs=10\n"
        f"stdout_logfile={logs}/{FALLBACK_SERVICE}.log\n"
        "stdout_logfile_maxbytes=2MB\nstdout_logfile_backups=2\n"
        "redirect_stderr=true\n")
    fd=os.open(str(config),os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,"O_NOFOLLOW",0),0o600)
    with os.fdopen(fd,"w") as file:
        file.write(command);file.flush();os.fsync(file.fileno())
    for args in (["supervisorctl","reread"],
                 ["supervisorctl","update",FALLBACK_SERVICE]):
        try:proc=subprocess.run(args,capture_output=True,timeout=20,check=False)
        except (OSError,subprocess.TimeoutExpired):
            raise Hold("HOLD_SUPERVISOR_LAUNCH_UNKNOWN")
        if proc.returncode!=0:raise Hold("HOLD_SUPERVISOR_LAUNCH_RC")
    return "SUPERVISOR_FALLBACK_START_REQUESTED_NOT_VERIFIED"

def activate():
    if ROOT.is_symlink() or not ROOT.is_dir() or not (CHECKOUT/".git").is_dir():
        raise Hold("HOLD_UNTRUSTED_NOX_ROOT")
    if not STATE.is_dir() or STATE.is_symlink() or not REPORTS.is_dir() or REPORTS.is_symlink():
        raise Hold("HOLD_UNTRUSTED_NATIVE_STATE")
    state={"schema":SCHEMA,"observed_at":utc(),"status":"STARTING",
           "source_only":False,"roles":CONTRACT,
           "task_owner_changed":False,"queue_created":False,
           "s03_modified":False,"combank_writes":0,"models_removed":0,
           "new_gpu_weights_loaded":0,"host_reboot":False,
           "generated_code_applied":False,"production_combank_accepted":"NOT_ATTESTED"}
    with locked():
        state["registry"]=verify_registry()
        state["stop_marker"]=stop_marker()
        probes=[model_id(p) for p in ROUTE_PORTS]
        state["probes"]=probes
        current=select(probes)
        state["original_selected"]=current
        if current:
            state["selected_route"]=current
            try:state["inference_status"]=bounded_inference(current)
            except Hold as exc:state["inference_status"]=str(exc)
            state["status"]=("EXISTING_CODER_INFERENCE_VERIFIED" if state.get("inference_status")=="MODEL_POST_INFERENCE_CONFIRMED" else "HOLD_MODEL_POST_UNVERIFIED")
            return state
        existing=backup_file()
        state["fallback_file"]=existing
        if existing=="MISSING":
            try:
                state["download"]=download_backup()
                existing="EXACT_PINNED_FILE_PRESENT"
            except Hold as exc:
                state["status"]="HOLD_NO_LIVE_CODER_MODEL"
                state["reason"]=str(exc)
                return state
            except (OSError,urllib.error.URLError,TimeoutError) as exc:
                state["status"]="HOLD_DOWNLOAD_UNAVAILABLE"
                state["reason"]=type(exc).__name__
                return state
        if existing=="EXACT_PINNED_FILE_PRESENT":
            state["fallback_file"]="EXACT_PINNED_FILE_PRESENT"
            try:
                state["launch"]=launch_backup()
            except Hold as exc:
                state["status"]="PINNED_BACKUP_READY_START_HOLD"
                state["reason"]=str(exc)
                return state
            state["status"]="FALLBACK_SERVICE_START_REQUESTED"
            # Supervisor ACK is not evidence that inference is alive.
            deadline=time.monotonic()+35
            while time.monotonic()<deadline:
                sample=model_id(FALLBACK_PORT)
                state["fallback_probe"]=sample
                if sample.get("status")=="MODEL_INDEX_RESPONDED":
                    route=select([sample])
                    if route:
                        state["selected_route"]=route
                        try:state["inference_status"]=bounded_inference(route)
                        except Hold as exc:state["inference_status"]=str(exc)
                        state["status"]=("FALLBACK_CODER_INFERENCE_VERIFIED" if state.get("inference_status")=="MODEL_POST_INFERENCE_CONFIRMED" else "HOLD_FALLBACK_POST_UNVERIFIED")
                        break
                time.sleep(3)
        return state

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--activate",action="store_true",required=True)
    parser.parse_args()
    state={"schema":SCHEMA,"observed_at":utc(),"status":"HOLD_NOT_RUN",
           "production_combank_accepted":"NOT_ATTESTED"}
    try:state=activate()
    except Hold as exc:
        state.update(status="HOLD",reason=str(exc))
    except Exception as exc:
        state.update(status="HOLD_RUNTIME_"+type(exc).__name__)
    try:atomic(REPORT,state)
    except Exception:pass
    print(json.dumps(state,ensure_ascii=False,sort_keys=True))
    if state.get("status") not in ("EXISTING_CODER_INFERENCE_VERIFIED",
                                  "FALLBACK_CODER_INFERENCE_VERIFIED"):
        raise SystemExit(75)

if __name__=="__main__":
    main()
