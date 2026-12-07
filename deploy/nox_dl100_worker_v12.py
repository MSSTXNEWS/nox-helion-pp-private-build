#!/usr/bin/env python3
"""NOX HELION MEGA-FAST V12: one native download owner and truthful final receipt.

First-party NOX code. Reuses deploy/load_all_models.sh and its model_map.json,
does not start/restart the mind, create queues, load GPU weights or touch S03,
STOP, COMBANK or user data. Max 100 workers with measured resource admission.
RUNNING is not ACCEPTED. Any missing final evidence means HOLD/UNKNOWN.
"""
from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import json
import math
import os
import signal
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import time

SCHEMA="nox.k1.megafast-dl100.v12"
ROOT=Path("/workspace/nox")
STOP_MARKERS=("STOP","STOP_ALL","stop.active","stop_global","NOX_STOP","owner_stop.active")
def active_stop_markers(root):
    state=root/"state"
    if state.is_symlink() or not state.is_dir():
        return ["STATE_UNKNOWN"]
    return [name for name in STOP_MARKERS
            if os.path.lexists(str(state/name))]
DENY=("gpt-oss-120b","body-mtp","ctx-7b-1m","ctx-14b-1m",
      "skywork-reward","bespoke-minicheck-7b","lynx-8b",
      "skywork-vl-reward","math-prm","flux2-klein-4b",
      "ace-step-1.5","prompt-guard")
LIMIT=100
DISK_FLOOR_GB=10
START_DISK_GB=12

def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()

def atomic(path,data):
    if path.is_symlink() or not path.parent.is_dir():
        raise RuntimeError("HOLD_REPORT_DESTINATION")
    fd,temp=tempfile.mkstemp(prefix=".nox-megafast-",dir=str(path.parent))
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as file:
            json.dump(data,file,ensure_ascii=False,sort_keys=True,allow_nan=False)
            file.write("\n");file.flush();os.fsync(file.fileno())
        os.chmod(temp,0o600);os.replace(temp,path)
    finally:
        if os.path.exists(temp):os.unlink(temp)

def read_json(path,cap=2_000_000):
    try:
        fd=os.open(str(path),os.O_RDONLY|os.O_NONBLOCK|getattr(os,"O_NOFOLLOW",0))
        with os.fdopen(fd,"rb") as stream:
            meta=os.fstat(stream.fileno())
            if not stat.S_ISREG(meta.st_mode) or meta.st_size>cap:return None
            raw=stream.read(cap+1)
        if len(raw)>cap:return None
        return json.loads(raw)
    except (OSError,ValueError,TypeError):
        return None

def cgroup_free_gb():
    for parent in (Path("/sys/fs/cgroup"),Path("/sys/fs/cgroup/memory")):
        try:
            v=(parent/"memory.max").read_text().strip()
            u=int((parent/"memory.current").read_text().strip())
            if v!="max": return max(0.0,(int(v)-u)/1e9)
        except (OSError,ValueError):
            pass
    return None

def available_memory_gb():
    """Use the tighter of host MemAvailable and cgroup headroom."""
    values=[]
    cgroup=cgroup_free_gb()
    if cgroup is not None:
        values.append(cgroup)
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                values.append(int(line.split()[1])*1024/1e9)
                break
    except (OSError,ValueError,IndexError):
        pass
    return min(values) if values else None

def free_gb():
    return shutil.disk_usage(ROOT).free/1e9

def lock_probe(path):
    if path.is_symlink():return False
    with path.open("a+") as fd:
        try:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            fcntl.flock(fd,fcntl.LOCK_UN)
            return True
        except BlockingIOError:
            return False

def original_91():
    src=ROOT/"control_repo/deploy/model_map.json"
    d=read_json(src,4_000_000)
    if type(d) is not list or not 80<=len(d)<=110:
        raise RuntimeError("HOLD_MODEL_MAP_INVALID")
    names=[v.get("name") for v in d if type(v) is dict]
    if len(set(names))!=len(names) or not all(type(v) is str for v in names):
        raise RuntimeError("HOLD_MODEL_MAP_NOT_UNIQUE")
    return d

def worker_count(free_disk,free_ram,number_models):
    if not math.isfinite(free_disk) or free_disk<START_DISK_GB:
        return 0
    if free_ram is None or not math.isfinite(free_ram) or free_ram<4.0:
        return 0  # Never launch a loader with unknown or exhausted RAM.
    # Reserve 3.5 GB host/cgroup memory and 10 GB disk.
    disk_capacity=max(1,int((free_disk-DISK_FLOOR_GB)/0.60))
    ram_capacity=max(1,int((free_ram-3.5)/0.28))
    return min(LIMIT,max(1,number_models),disk_capacity,ram_capacity)

def main(root):
    if root!=ROOT or root.is_symlink() or not (root/"state").is_dir():
        raise RuntimeError("HOLD_WRONG_K1_ROOT")
    checkout=root/"control_repo"
    if not (checkout/".git").is_dir():
        raise RuntimeError("HOLD_NO_CHECKOUT")
    map_rows=original_91()
    report=root/"control_reports/nox_dl100_final.json"
    if not report.parent.is_dir():
        raise RuntimeError("HOLD_REPORT_DIR_MISSING")
    lock_path=root/"state/nox_dl100_worker.lock"
    with lock_path.open("a+") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        start=time.time()
        summary={
            "schema":SCHEMA,"started_utc":now(),"status":"PREPARING",
            "model_map_count":len(map_rows),
            "download_pool_limit":LIMIT,"effective_download_workers":0,
            "actual_http_connections":"NOT_MEASURED","actual_auto15":"NOT_ATTESTED",
            "model_services_changed":False,"training_started":False,
            "unique_model_weights_deleted":False,"backups_created":False,
            "disk_free_before_gb":round(free_gb(),3),
            "cgroup_free_before_gb":cgroup_free_gb(),
            "available_ram_before_gb":available_memory_gb(),
            "downloaded":[],"already_present":[],"failed":{},
            "skipped":{},"reason":"INITIAL",
        }
        try:
            early_stops=active_stop_markers(root)
            if early_stops:
                summary.update(status="HOLD_STOP_ACTIVE",
                               reason="STOP_OR_STATE_"+",".join(early_stops))
                return summary
            for name in ("sequence.lock","download_all.lock","cleanup_detail.lock"):
                if not lock_probe(root/"state"/name):
                    summary.update(status="HOLD_OTHER_OWNER",
                                   reason="ACTIVE_"+name)
                    return summary
            available_disk=free_gb()
            available_ram=available_memory_gb()
            n=worker_count(available_disk,available_ram,len(map_rows))
            summary["effective_download_workers"]=n
            if n==0:
                disk_bad=not math.isfinite(available_disk) or available_disk<START_DISK_GB
                summary.update(
                    status="HOLD_DISK_RESERVE" if disk_bad else "HOLD_MEMORY_RESERVE",
                    reason="LESS_THAN_12GB_FREE" if disk_bad else
                           "LESS_THAN_4GB_AVAILABLE_OR_MEMORY_UNVERIFIED")
                return summary
            launcher=checkout/"deploy/load_all_models.sh"
            if not launcher.is_file() or launcher.is_symlink():
                raise RuntimeError("HOLD_NO_ORIGINAL_LOADER")
            original=checkout/"deploy/load_all_models.py"
            if not original.is_file() or original.is_symlink():
                raise RuntimeError("HOLD_LOADER_NOT_REGULAR")
            log_file=root/"control_reports/nox_dl100_download.log"
            env=dict(os.environ)
            env.update({
                "NOX_ROOT":str(ROOT),"NOX_DEPLOY_DIR":str(checkout/"deploy"),
                "NOX_DL_WORKERS":str(n),"NOX_DL_FILE_WORKERS":"1",
                "NOX_LOAD_SERVE":"0","NOX_LOAD_WARM":"0","NOX_PLACEMENT":"disk",
                "NOX_DOWNLOAD_ONLY":"1",
                "NOX_LOAD_GPU_TIER":"0","NOX_LOAD_HEAVY":"0",
                "NOX_DL_FLOOR_GB":str(DISK_FLOOR_GB),
                "NOX_RAM_HEADROOM_GB":"16",
                "NOX_LOAD_UPDATE_DOC":"0","NOX_CPU_THREADS":"4",
                "NOX_LOAD_FORCE":"0","NOX_LOAD_SKIP":",".join(DENY),
                "CUDA_VISIBLE_DEVICES":"",
            })
            summary.update(status="RUNNING_NATIVE_LOADER",reason="AWAITING_REAL_REPORT")
            atomic(report,summary)
            with log_file.open("a",encoding="utf-8") as log:
                log.write("NOX MEGA-FAST start="+now()+" workers="+str(n)+"\n")
                log.flush()
                # Run existing loader once; don't create another queue or downloader.
                proc=subprocess.Popen(["bash",str(launcher)],cwd=str(root),env=env,
                                      stdout=log,stderr=subprocess.STDOUT,
                                      stdin=subprocess.DEVNULL,start_new_session=True)
                summary["loader_pid"]=proc.pid
                atomic(report,summary)
                started=time.monotonic()
                code=None
                while code is None:
                    try:
                        code=proc.wait(timeout=30)
                        break
                    except subprocess.TimeoutExpired:
                        avail=available_memory_gb()
                        disk=free_gb()
                        summary.update(last_heartbeat_utc=now(),
                                       disk_free_live_gb=round(disk,3),
                                       available_ram_live_gb=avail)
                        stops=active_stop_markers(root)
                        if stops:
                            summary.update(status="HOLD_STOP_ACTIVE",
                                           reason="STOP_DURING_DOWNLOAD_"+",".join(stops))
                            code=126
                        elif disk<DISK_FLOOR_GB or (
                                avail is not None and avail<2.5):
                            summary.update(status="HOLD_RESOURCE_WATCHDOG",
                                           reason="DISK_OR_RAM_RESERVE_EXHAUSTED")
                            code=125
                        elif time.monotonic()-started>10800:
                            summary.update(status="HOLD_DOWNLOAD_TIMEOUT",
                                           reason="NATIVE_LOADER_OVER_TIME_LIMIT")
                            code=124
                        if code is not None:
                            # Child loader and its children share one process
                            # group. Killing bash only leaves downloads alive.
                            try:os.killpg(proc.pid,signal.SIGTERM)
                            except ProcessLookupError:pass
                            try:proc.wait(timeout=10)
                            except subprocess.TimeoutExpired:
                                try:os.killpg(proc.pid,signal.SIGKILL)
                                except ProcessLookupError:pass
                                proc.wait()
                            break
                        atomic(report,summary)
            summary["loader_returncode"]=code
            if code in (124,125,126):
                return summary
            finish_stops=active_stop_markers(root)
            if finish_stops:
                summary.update(status="HOLD_STOP_ACTIVE",
                               reason="STOP_AT_RECEIPT_"+",".join(finish_stops))
                return summary
            native_path=root/"state/load_all_models_report.json"
            native=read_json(native_path)
            fresh=(native_path.is_file() and native_path.stat().st_mtime>=start)
            if type(native) is not dict or not fresh:
                summary.update(status="HOLD_NO_FRESH_NATIVE_RECEIPT",
                               reason="SCRIPT_RETURN_IS_NOT_PROOF")
                return summary
            downloaded=native.get("downloaded")
            present=native.get("present")
            failed=native.get("failed")
            skipped=native.get("skipped")
            if not(type(downloaded) is list and type(present) is list and
                   type(failed) is dict and type(skipped) is dict):
                summary.update(status="HOLD_MALFORMED_NATIVE_RECEIPT",
                               reason="REPORT_SCHEMA_INCOMPLETE")
                return summary
            summary.update(downloaded=downloaded,already_present=present,
                           failed=failed,skipped=skipped)
            if code!=0 or failed:
                summary.update(status="PARTIAL_DOWNLOAD",
                               reason="NATIVE_LOADER_ERROR")
            elif skipped:
                summary.update(status="PARTIAL_DOWNLOAD",
                               reason="NATIVE_LOADER_SKIPPED_ITEMS")
            else:
                summary.update(status="SOURCE_DOWNLOAD_REPORTED",
                               reason="REQUIRES_MODEL_SHA_AND_RUNTIME_ACCEPTANCE")
            # Fast read-only inventory; no new model services.
            inventory=checkout/"deploy/nox_autonomic_model_inventory_v12.py"
            if inventory.is_file() and not inventory.is_symlink():
                try:
                    p=subprocess.run([sys.executable,"-B",str(inventory),
                                      "--root",str(root),"--once"],
                                     capture_output=True,text=True,timeout=25)
                    inv=read_json(root/"control_reports/nox_models_boot_inventory_v12.json")
                    summary["inventory_status"]="REFRESHED" if p.returncode==0 and inv else "HOLD"
                    summary["inventory_sha_proof"]="NOT_RECALCULATED"
                except (OSError,subprocess.TimeoutExpired):
                    summary["inventory_status"]="UNAVAILABLE"
            census=checkout/"deploy/nox_k1_megafast_census_v12.py"
            if census.is_file() and not census.is_symlink():
                try:
                    c=subprocess.run([sys.executable,"-B",str(census),"--once"],
                                     capture_output=True,text=True,timeout=30)
                    summary["end_to_end_census"]="PUBLISHED" if c.returncode==0 else "HOLD"
                except (OSError,subprocess.TimeoutExpired):
                    summary["end_to_end_census"]="UNAVAILABLE"
            return summary
        finally:
            summary["finished_utc"]=now()
            summary["duration_s"]=round(time.time()-start,2)
            summary["disk_free_after_gb"]=round(free_gb(),3)
            atomic(report,summary)

def cli():
    p=argparse.ArgumentParser()
    p.add_argument("--root",default="/workspace/nox")
    p.add_argument("--selftest",action="store_true")
    args=p.parse_args()
    if args.selftest:
        assert worker_count(11.9,5,50)==0
        assert worker_count(60.0,None,50)==0
        assert worker_count(60.0,3.8,50)==0
        assert 1<=worker_count(14.0,4.0,50)<=100
        assert worker_count(60.0,100.0,50)<=50
        print(json.dumps({"selftest":"PASS","native_K1":"NOT_RUN"}))
        return
    try:
        result=main(Path(args.root))
        print(json.dumps(result,ensure_ascii=False,sort_keys=True))
    except Exception as exc:
        # Keep a truthful terminal HOLD even when the runner fails unusually.
        output={"schema":SCHEMA,"observed_at_utc":now(),
                "status":"HOLD_RUNTIME_EXCEPTION",
                "reason":str(exc)[:160],
                "K1_success":"UNVERIFIED"}
        try:
            # Do not overwrite another worker's legitimate final report
            # when the lock is already owned by a running attempt.
            atomic(ROOT/"control_reports/nox_dl100_attempt_error.json",output)
        except Exception:
            pass
        print(json.dumps(output,ensure_ascii=False))
        raise SystemExit(75)

if __name__=="__main__":
    cli()
