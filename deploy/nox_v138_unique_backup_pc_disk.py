#!/usr/bin/env python3
"""NOX v13.8: ONE encrypted unique-state snapshot on owner PC + ONE on K1 disk.

No downloaded model weights, caches, Git repository clones, logs or secrets.
Uses owner-configured age public recipient and authenticated PC v13.8 receiver
over an OWNER-MANAGED SSH reverse tunnel. Both independent file SHA and PC
readback must match to mark BACKUP_VERIFIED_2_OF_2. Never claim a backup when
the PC is not connected, S03/COMBANK not found, disk headroom is low,
source is changing or encryption is unavailable.

The private config is state/nox_pc_backup_v138.json (0600):
 {"schema":"nox.pc-backup-config.v13.8","age_recipient":"age1...",
  "token":"private >=32 characters", "url":"http://127.0.0.1:8765"}
This config MUST NOT be committed or printed. Server does not store a secret
age decryption key (that key stays with the owner on PC).
"""
from __future__ import annotations

import datetime as dt
import fcntl
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import stat
import subprocess
import sys
import tarfile
import tempfile
import time

ROOT=Path("/workspace/nox")
STATE=ROOT/"state"
REPORTS=ROOT/"control_reports"
CFG=STATE/"nox_pc_backup_v138.json"
BACKUP_DIR=STATE/"nox_unique_backup_disk"
ARCHIVE=BACKUP_DIR/"current.tar.gz.age"
REPORT=REPORTS/"NOX_V138_UNIQUE_PC_DISK_BACKUP.json"
LOCK=STATE/"nox_v138_backup.lock"
SCHEMA="nox.unique.backup.pc-disk.v13.8"
PC_HOST="127.0.0.1"
PC_PORT=8765
PC_SCHEMA="nox.pc-backup-receiver.v13.8"
PC_NAME="current.age"
FLOOR=12*1024**3
MAX_BYTES=4*1024**3
MAX_FILES=80000
MAX_SECONDS=650
STOP=("STOP","STOP_ALL","stop.active","stop_global","NOX_STOP","owner_stop.active")
PATHS=(
 "state/tasks/UNIFIED_TASKS.json",
 "state/nox_work.json",
 "state/selfwork",
 "state/nox_subagents",
 "state/nox_v12_continuity",
 "state/nox_auto15_native_v12_8",
 "state/model_shas",
 "state/s03",
 "s03",
)
DB=Path("/var/lib/nox-kombank-v10e/accepted.sqlite3")
class Hold(RuntimeError):pass
def now():return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
def digest(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(4<<20),b""):h.update(b)
    return h.hexdigest()
def atomic(p,x):
    if p.is_symlink() or p.parent.is_symlink() or not p.parent.is_dir():
        raise Hold("HOLD_REPORT_DIRECTORY")
    fd,temp=tempfile.mkstemp(prefix=".nox138-backup-",dir=str(p.parent))
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as file:
            json.dump(x,file,ensure_ascii=False,sort_keys=True,allow_nan=False)
            file.write("\n");file.flush();os.fsync(file.fileno())
        os.chmod(temp,0o600);os.replace(temp,p)
    finally:
        if os.path.exists(temp):os.unlink(temp)
def stop():
    for name in STOP:
        if os.path.lexists(str(STATE/name)):
            raise Hold("HOLD_STOP_ACTIVE")
def config():
    if CFG.is_symlink() or not CFG.is_file():
        raise Hold("HOLD_PRIVATE_PC_CONFIG_ABSENT")
    if CFG.stat().st_mode & 0o077:
        raise Hold("HOLD_PRIVATE_PC_CONFIG_PERMISSIONS")
    d=json.loads(CFG.read_bytes())
    if (type(d) is not dict or d.get("schema")!="nox.pc-backup-config.v13.8"
        or d.get("url")!="http://127.0.0.1:8765"
        or type(d.get("token")) is not str or len(d["token"])<32
        or type(d.get("age_recipient")) is not str
        or not re.fullmatch(r"age1[02-9ac-hj-np-z]{40,100}",d["age_recipient"])):
        raise Hold("HOLD_PRIVATE_PC_CONFIG_INVALID")
    return d
def get_pc(config,path):
    conn=http.client.HTTPConnection(PC_HOST,PC_PORT,timeout=12)
    try:
        conn.request("GET",path,headers={"X-NOX-Backup-Token":config["token"]})
        resp=conn.getresponse()
        raw=resp.read(4096)
        if resp.status!=200 or len(raw)>=4096:
            raise Hold("HOLD_PC_READBACK_HTTP")
        d=json.loads(raw)
        if type(d) is not dict or d.get("schema")!=PC_SCHEMA:
            raise Hold("HOLD_PC_SERVICE_NOT_ATTESTED")
        return d
    except (OSError,ValueError,TypeError):
        raise Hold("HOLD_PC_UNREACHABLE_OR_INVALID")
    finally:conn.close()
def put_pc(cfg,path,sha,size):
    conn=http.client.HTTPConnection(PC_HOST,PC_PORT,timeout=60)
    try:
        conn.putrequest("PUT","/backups/"+PC_NAME)
        conn.putheader("Content-Length",str(size))
        conn.putheader("X-NOX-Backup-Token",cfg["token"])
        conn.putheader("X-NOX-Replace","current-v138")
        conn.putheader("X-NOX-SHA256",sha)
        conn.endheaders()
        with path.open("rb") as f:
            while True:
                data=f.read(4<<20)
                if not data:break
                conn.send(data)
        resp=conn.getresponse()
        body=resp.read(4096)
        if resp.status!=201:
            raise Hold("HOLD_PC_UPLOAD_HTTP")
        receipt=json.loads(body)
        if receipt.get("schema")!=PC_SCHEMA or receipt.get("sha256")!=sha or receipt.get("bytes")!=size:
            raise Hold("HOLD_PC_RECEIVER_ACK_MISMATCH")
    except (OSError,TypeError,ValueError):
        raise Hold("HOLD_PC_UPLOAD_FAILED")
    finally:conn.close()
def free():
    info=os.statvfs(str(ROOT))
    return info.f_bavail*info.f_frsize
def safe_source(path):
    if path.is_symlink() or not path.is_file():raise Hold("HOLD_BACKUP_SYMLINK_OR_KIND")
    s=path.stat()
    if not stat.S_ISREG(s.st_mode) or s.st_nlink!=1:raise Hold("HOLD_BACKUP_NONREGULAR_OR_HARDLINK")
    return s
def enumerate_sources():
    sources=[]
    found_s03=False
    for rel in PATHS:
        path=ROOT/rel
        if not path.exists():
            continue
        if rel in ("s03","state/s03"):found_s03=True
        if path.is_symlink():
            raise Hold("HOLD_SOURCE_SYMLINK:"+rel)
        if path.is_file():
            sources.append((path,rel))
            continue
        if not path.is_dir():raise Hold("HOLD_SOURCE_KIND:"+rel)
        for folder,dirs,files in os.walk(path,followlinks=False):
            base=Path(folder)
            for name in dirs:
                if (base/name).is_symlink():raise Hold("HOLD_SOURCE_INNER_SYMLINK")
            for name in files:
                obj=base/name
                sources.append((obj,obj.relative_to(ROOT).as_posix()))
    if not found_s03:
        raise Hold("HOLD_AUTHORITATIVE_S03_PATH_UNCONFIRMED")
    if not (ROOT/"state/tasks/UNIFIED_TASKS.json").is_file():
        raise Hold("HOLD_ORIGINAL_TASK_QUEUE_ABSENT")
    if not DB.is_file() or DB.is_symlink():
        raise Hold("HOLD_AUTHORITATIVE_COMBANK_SQLITE_ABSENT")
    if len(sources)>MAX_FILES:raise Hold("HOLD_BACKUP_FILE_COUNT_LIMIT")
    size=0
    for f,rel in sources:
        st=safe_source(f)
        size+=st.st_size
        if size>MAX_BYTES:raise Hold("HOLD_BACKUP_SCOPE_TOO_LARGE")
    return sources,size
def sqlite_snapshot(dest):
    if DB.is_symlink():raise Hold("HOLD_COMBANK_DB_SYMLINK")
    src=sqlite3.connect("file:"+str(DB)+"?mode=ro",uri=True,timeout=10)
    db=sqlite3.connect(str(dest),timeout=10)
    try:
        src.backup(db,pages=128,sleep=0.1)
        db.commit()
        check=db.execute("PRAGMA quick_check").fetchone()
        if not check or check[0]!="ok":raise Hold("HOLD_SQLITE_SNAPSHOT_CHECK")
    finally:
        db.close();src.close()
def encrypted_snapshot(path,recipient,sources,db_snapshot):
    age=shutil.which("age")
    if not age:raise Hold("HOLD_AGE_ENCRYPTOR_NOT_INSTALLED")
    with path.open("wb") as target:
        p=subprocess.Popen([age,"-r",recipient],stdin=subprocess.PIPE,
                           stdout=target,stderr=subprocess.PIPE,close_fds=True)
        started=time.monotonic()
        try:
            if p.stdin is None:raise Hold("HOLD_AGE_STDIN")
            with tarfile.open(fileobj=p.stdin,mode="w|gz",format=tarfile.PAX_FORMAT) as tar:
                for source,name in sources:
                    stop()
                    if time.monotonic()-started>MAX_SECONDS:raise Hold("HOLD_BACKUP_TIME_BUDGET")
                    stat0=safe_source(source)
                    with source.open("rb") as f:
                        info=tar.gettarinfo(fileobj=f,arcname=name)
                        if info is None or not info.isfile():raise Hold("HOLD_TAR_KIND")
                        tar.addfile(info,f)
                    stat1=safe_source(source)
                    if stat0.st_size!=stat1.st_size or stat0.st_mtime_ns!=stat1.st_mtime_ns:
                        raise Hold("HOLD_SOURCE_CHANGED_DURING_SNAPSHOT")
                with db_snapshot.open("rb") as f:
                    info=tar.gettarinfo(fileobj=f,arcname="external/combank/accepted.sqlite3")
                    tar.addfile(info,f)
            p.stdin.close()
            try:rc=p.wait(timeout=45)
            except subprocess.TimeoutExpired:raise Hold("HOLD_AGE_TIMEOUT")
            if rc!=0:raise Hold("HOLD_AGE_ENCRYPTION_FAILED")
        except Exception:
            try:
                if p.stdin and not p.stdin.closed:p.stdin.close()
            except OSError:pass
            try:p.kill();p.wait(timeout=3)
            except (OSError,subprocess.TimeoutExpired):pass
            raise
        target.flush();os.fsync(target.fileno())
def backup():
    if ROOT.is_symlink() or not ROOT.is_dir() or STATE.is_symlink() or not STATE.is_dir():
        raise Hold("HOLD_K1_NATIVE_ROOT")
    if os.geteuid()!=0:raise Hold("HOLD_ROOT_REQUIRED_FOR_SQLITE_BACKUP")
    if REPORTS.is_symlink() or not REPORTS.is_dir():raise Hold("HOLD_REPORT_DIR")
    if LOCK.is_symlink():raise Hold("HOLD_LOCK_SYMLINK")
    with LOCK.open("a+") as lk:
        try:fcntl.flock(lk,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise Hold("HOLD_PARALLEL_BACKUP")
        report={"schema":SCHEMA,"observed_at":now(),"status":"HOLD",
                "hot_weights_copied":False,"cold_weights_copied":False,
                "S03_state_backed_up":False,"combank_online_snapshot":False,
                "pc_verified":False,"disk_verified":False}
        try:
            stop()
            cfg=config()
            health=get_pc(cfg,"/health")
            if health.get("protocol")!=138 or health.get("status")!="OWNER_PC_BACKUP_RECEIVER_READY":
                raise Hold("HOLD_PC_RECEIVER_NOT_READY")
            sources,total=enumerate_sources()
            if BACKUP_DIR.is_symlink():raise Hold("HOLD_BACKUP_DIRECTORY_SYMLINK")
            BACKUP_DIR.mkdir(mode=0o700,exist_ok=True)
            reserve=FLOOR+max(total*2,512*1024**2)
            if free()<reserve:
                raise Hold("HOLD_DISK_RESERVE_FOR_BACKUP")
            fd,temp=tempfile.mkstemp(prefix=".nox-unique-",dir=str(BACKUP_DIR))
            os.close(fd)
            fd,dbtemp=tempfile.mkstemp(prefix=".nox-combank-",dir=str(BACKUP_DIR))
            os.close(fd)
            try:
                sqlite_snapshot(Path(dbtemp))
                report["combank_online_snapshot"]=True
                encrypted_snapshot(Path(temp),cfg["age_recipient"],sources,Path(dbtemp))
                sz=Path(temp).stat().st_size
                archive_hash=digest(Path(temp))
                report.update(snapshot_sha256=archive_hash,snapshot_bytes=sz,
                              source_files=len(sources),source_bytes=total)
                stop()
                if free()<FLOOR:raise Hold("HOLD_DISK_RESERVE_AFTER_SNAPSHOT")
                put_pc(cfg,Path(temp),archive_hash,sz)
                check=get_pc(cfg,"/backups/"+PC_NAME+"?sha256=1")
                if check.get("sha256")!=archive_hash or check.get("bytes")!=sz:
                    raise Hold("HOLD_PC_BACKUP_SHA_READBACK")
                report["pc_verified"]=True
                if ARCHIVE.is_symlink():raise Hold("HOLD_DISK_BACKUP_SYMLINK")
                os.chmod(temp,0o600)
                os.replace(temp,ARCHIVE)
                if digest(ARCHIVE)!=archive_hash:raise Hold("HOLD_LOCAL_BACKUP_SHA_READBACK")
                if free()<FLOOR:raise Hold("HOLD_DISK_FLOOR_AFTER_COMMIT")
                report["disk_verified"]=True
                report["S03_state_backed_up"]=True
                report["status"]="BACKUP_VERIFIED_2_OF_2_ENCRYPTED"
            finally:
                for p in (temp,dbtemp):
                    if os.path.exists(p):os.unlink(p)
        except (Hold,OSError,ValueError,TypeError,sqlite3.Error,subprocess.TimeoutExpired) as exc:
            report["status"]="HOLD"
            report["reason"]=str(exc) if isinstance(exc,Hold) else type(exc).__name__
        report["completed_at"]=now()
        atomic(REPORT,report)
        print(json.dumps({k:v for k,v in report.items()
                          if k not in ("snapshot_sha256",)},
                         sort_keys=True,ensure_ascii=False))
        return 0 if report["status"]=="BACKUP_VERIFIED_2_OF_2_ENCRYPTED" else 75
def selftest():
    assert ARCHIVE.name.endswith(".age")
    assert set(STOP)=={"STOP","STOP_ALL","stop.active","stop_global","NOX_STOP","owner_stop.active"}
    assert FLOOR==12*1024**3 and MAX_BYTES==4*1024**3
    assert "model_shas" in PATHS[-3] or "model_shas" in PATHS
    return {"schema":SCHEMA,"selftest":"PASS_SOURCE_CONTRACTS",
            "checks":4,"K1":"NOT_PROBED"}
if __name__=="__main__":
    try:
        if len(sys.argv)==2 and sys.argv[1]=="--selftest":
            print(json.dumps(selftest(),sort_keys=True));sys.exit(0)
        if len(sys.argv)!=2 or sys.argv[1]!="--apply":
            raise Hold("HOLD_EXPLICIT_APPLY")
        sys.exit(backup())
    except (Hold,OSError,ValueError,TypeError) as e:
        print(json.dumps({"schema":SCHEMA,"status":"HOLD",
                          "reason":str(e) if isinstance(e,Hold) else type(e).__name__},
                         ensure_ascii=False))
        sys.exit(75)
