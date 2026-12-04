"""Counts proved selfwork leases, not configured/queued agents or tokens."""
import argparse
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import re
import stat
import time
from queue_import import raw_file

LOCK=re.compile(r"^[0-9]+:\s+FLOCK\s+ADVISORY\s+WRITE\s+([0-9]+)\s+([0-9a-fA-F]+):([0-9a-fA-F]+):([0-9]+)\s",re.M)
NAME=re.compile(r"gpu[0-9]{1,3}\.[0-9]{1,3}\.lock\Z")

def holds(text):
    return {(int(a),int(b,16),int(c,16),int(d)) for a,b,c,d in LOCK.findall(text)}

def worker_argv(root,data):
    paths={str(root/"razum/selfwork.py").encode(),str(root/"ops/selfwork.py").encode(),
           str(root/"control_repo/deploy/razum/selfwork.py").encode()}
    args=data.split(b"\x00")
    return any(x in paths and args[i+1:i+2]==[b"serve"] for i,x in enumerate(args))

def activity(root,now=None):
    now=time.time() if now is None else now
    proc=Path("/proc")
    checked=[]
    known=(root/"state/admission")
    try:
        if not known.is_dir() or known.is_symlink() or known.resolve()!=known.absolute():
            raise ValueError()
        actual=holds(raw_file(proc/"locks").decode())
        for p in list(known.glob("gpu*"))[:130]:
            if not NAME.fullmatch(p.name): continue
            try:
                info=json.loads(raw_file(p))
                if (type(info) is not dict or not isinstance(info.get("owner"),str) or
                    not info["owner"].startswith("selfwork:") or not info.get("purpose") or
                    type(info.get("pid")) is not int or not 1<=info["pid"]<4194304 or
                    type(info.get("ts")) not in (int,float) or not 0<=now-info["ts"]<=900):
                    continue
                meta=p.lstat()
                if not stat.S_ISREG(meta.st_mode): continue
                key=(info["pid"],os.major(meta.st_dev),os.minor(meta.st_dev),meta.st_ino)
                if key not in actual or not worker_argv(root,raw_file(proc/str(info["pid"])/"cmdline")): continue
                checked.append(key)
            except (OSError,ValueError,TypeError):
                continue
        again=holds(raw_file(proc/"locks").decode())
        return {"observation":"lease_snapshot","confirmed_held_selfwork_gpu_leases":len(set(checked) & again),
                "total_active_agents":None,"model_token_generation_verified":False}
    except (OSError,ValueError,UnicodeError):
        return {"observation":"lease_evidence_unavailable","confirmed_held_selfwork_gpu_leases":None,
                "total_active_agents":None,"model_token_generation_verified":False}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,required=True)
    a=p.parse_args()
    print(json.dumps({"schema":"nox.selfwork.activity.v1","at_utc":datetime.now(timezone.utc).isoformat(),
                      **activity(a.root)}))
