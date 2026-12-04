#!/usr/bin/env python3
"""Read-only resource inventory. Optional coder probe is two fixed GETs, no inference."""
import argparse
import csv
import datetime
import http.client
import json
import math
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess
import time

MAX_BODY = 64 * 1024
ALIAS = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}")
_ALLOWED_GPU_MODEL = re.compile(r"[A-Za-z0-9 ()._+-]{1,120}")

def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")

def bounded(path, limit=MAX_BODY, reject_symlink=False):
    flags = os.O_RDONLY | os.O_NONBLOCK | (os.O_NOFOLLOW if reject_symlink else 0)
    fd = os.open(path, flags)
    with os.fdopen(fd, "rb") as file:
        if not stat.S_ISREG(os.fstat(file.fileno()).st_mode):
            raise ValueError("not a regular file")
        data = file.read(limit + 1)
        if len(data) > limit:
            raise ValueError("oversized file")
        return data.decode("utf-8")

def cgroup_dirs(membership, mountinfo, controller):
    """Return caller-visible cgroup hierarchy, leaf first. Never guess a default path."""
    member = {}
    for line in membership.splitlines():
        bits = line.split(":", 2)
        if len(bits) == 3:
            _, names, value = bits
            if value.startswith("/") and ".." not in PurePosixPath(value).parts:
                for name in names.split(","):
                    member[name] = PurePosixPath(value)
    def unescape(path):
        return re.sub(r"\\([0-7]{3})",lambda m: chr(int(m.group(1),8)),path)
    candidates = []
    for line in mountinfo.splitlines():
        left, sep, right = line.partition(" - ")
        a, b = left.split(), right.split()
        if not sep or len(a)<5 or len(b)<3:
            continue
        v2 = b[0] == "cgroup2"
        if not (v2 or b[0] == "cgroup" and controller in b[2].split(",")):
            continue
        cg = member.get("" if v2 else controller)
        if cg is None:
            continue
        root = PurePosixPath(unescape(a[3]))
        mount = Path(unescape(a[4]))
        if not mount.is_absolute() or ".." in mount.parts:
            continue
        try:
            rel = cg.relative_to(root)
        except ValueError:
            continue
        leaf = mount.joinpath(*rel.parts)
        dirs = [leaf]
        while dirs[-1] != mount:
            dirs.append(dirs[-1].parent)
        candidates.append((len(root.parts),bool(v2),dirs))
    if not candidates:
        return None, []
    _, v2, dirs = min(candidates,key=lambda x:(x[0],not x[1]))
    return int(2 if v2 else 1), dirs

def int_nonnegative(value):
    if not re.fullmatch(r"[0-9]{1,20}",value):
        raise ValueError("invalid number")
    return int(value)

def resource_limits(membership, mounts, reader=bounded):
    csv = {}
    for ctl in ("cpu","memory"):
        version, dirs = cgroup_dirs(membership,mounts,ctl)
        values, headroom = [],[]
        complete = bool(dirs)
        for directory in dirs:
            try:
                if ctl == "cpu":
                    if version == 2:
                        cap,period=reader(directory/"cpu.max",256).split()
                    else:
                        cap,period=[reader(directory/name,256).strip() for name in ("cpu.cfs_quota_us","cpu.cfs_period_us")]
                    period=int_nonnegative(period)
                    if period == 0:
                        raise ValueError("invalid period")
                    if cap not in ("max","-1"):
                        positive=int_nonnegative(cap)
                        if positive == 0:
                            raise ValueError("invalid quota")
                        values.append(positive/period)
                else:
                    cap,current=[reader(directory/name,256).strip() for name in (("memory.max","memory.current") if version==2 else ("memory.limit_in_bytes","memory.usage_in_bytes"))]
                    usage=int_nonnegative(current)
                    if cap != "max":
                        ceiling=int_nonnegative(cap)
                        # Linux cgroup v1 represents unlimited as architecture-sized near-maximum.
                        if not (version==1 and ceiling >= (1<<62)):
                            values.append(ceiling); headroom.append(max(0,ceiling-usage))
            except (OSError,ValueError):
                complete=False
        csv[ctl]={
            "version":version,"scope":"visible_cgroup_hierarchy",
            "status":"measured" if values and complete else "visible_partial" if values else "no_visible_limit" if complete else "unknown",
            "minimum":min(values,default=None),
        }
        if ctl=="memory":
            csv[ctl]["headroom_bytes"]=min(headroom,default=None)
    return csv

def meminfo(text):
    out={}
    for line in text.splitlines():
        m=re.fullmatch(r"(MemTotal|MemAvailable|SwapTotal|SwapFree):\s+([0-9]{1,15}) kB",line)
        if m:
            out[m.group(1)] = int(m.group(2))*1024
    return out

def parse_gpu(text):
    result=[]
    for row in csv.reader(text.splitlines(),skipinitialspace=True):
        if len(row)!=4:
            raise ValueError("invalid GPU response")
        i,name,total,free=[x.strip() for x in row]
        idx,mib,available=map(int_nonnegative,(i,total,free))
        if not _ALLOWED_GPU_MODEL.fullmatch(name) or available>mib or any(v["index"]==idx for v in result):
            raise ValueError("invalid GPU row")
        result.append({"index":idx,"model":name,"total_mib":mib,"free_mib":available})
    return result

def gpu_inventory():
    binary=shutil.which("nvidia-smi",path="/usr/bin:/bin:/usr/local/nvidia/bin")
    if not binary:
        return {"status":"not_available","devices":[]}
    try:
        p=subprocess.run([binary,"--query-gpu=index,name,memory.total,memory.free",
                          "--format=csv,noheader,nounits"], stdout=subprocess.PIPE,
                         stderr=subprocess.DEVNULL,timeout=4,check=True,
                         env={"PATH":"/usr/bin:/bin:/usr/local/nvidia/bin","LC_ALL":"C"})
        devices=parse_gpu(p.stdout.decode("utf-8"))
        return {"status":"measured" if devices else "no_visible_devices","devices":devices}
    except (OSError,ValueError,subprocess.SubprocessError):
        return {"status":"unknown","devices":[]}

def check_topology(topo,port,alias,now):
    if type(port) is not int or not 1<=port<=65535 or not ALIAS.fullmatch(alias):
        return "invalid_approved_target"
    if not isinstance(topo,dict):
        return "invalid_topology"
    t=topo.get("ts")
    if type(t) not in (int,float) or not math.isfinite(t) or not 0<=now-t<=300:
        return "stale_or_missing_topology"
    advisors=topo.get("advisors")
    c=advisors.get("coder") if isinstance(advisors,dict) else None
    if not isinstance(c,dict):
        return "coder_mapping_missing"
    if not (c.get("status")=="up" and c.get("via")=="direct" and c.get("kind")=="resident"
            and type(c.get("port")) is int and c["port"]==port and c.get("model")==alias
            and c.get("url")==f"http://127.0.0.1:{port}"):
        return "coder_mapping_not_exact_direct_resident"
    body, swap=topo.get("body"),topo.get("swap")
    if any(isinstance(role,dict) and (role.get("port")==port or
           role.get("url")==f"http://127.0.0.1:{port}") for role in (body,swap)):
        return "coder_endpoint_not_dedicated"
    if topo.get("body_url")==f"http://127.0.0.1:{port}":
        return "coder_endpoint_not_dedicated"
    return None

def local_get(port,path):
    if path not in ("/health","/v1/models"):
        raise ValueError("invalid probe path")
    conn=http.client.HTTPConnection("127.0.0.1",port,timeout=2)
    try:
        conn.request("GET",path,headers={"Accept":"application/json","Connection":"close"})
        response=conn.getresponse()
        if response.status != 200:
            raise ValueError("probe status")
        # Hard total wall budget for the body, even if an endpoint dribbles bytes.
        deadline=time.monotonic()+2
        body=bytearray()
        while len(body)<=MAX_BODY:
            if time.monotonic()>=deadline:
                raise TimeoutError("probe timed out")
            chunk=response.read1(min(MAX_BODY+1-len(body),4096))
            if not chunk:
                break
            body+=chunk
        if not body or len(body)>MAX_BODY:
            raise ValueError("invalid probe response size")
        return json.loads(body)
    finally:
        conn.close()

def probe(topo,port,alias,*,now,get=local_get):
    why=check_topology(topo,port,alias,now)
    if why:
        return {"status":"HOLD","reason":why}
    try:
        health=get(port,"/health")
        if not isinstance(health,dict) or health.get("status")!="ok":
            return {"status":"HOLD","reason":"health_not_ready"}
        result=get(port,"/v1/models")
        rows=result.get("data") if isinstance(result,dict) else None
        if not isinstance(rows,list) or len(rows)!=1 or not isinstance(rows[0],dict) or rows[0].get("id")!=alias:
            return {"status":"HOLD","reason":"exact_single_live_alias_not_verified"}
        return {"status":"READY_METADATA_ONLY","alias":alias,"via":"direct", "inference_run":False}
    except (OSError,ValueError,http.client.HTTPException):
        return {"status":"HOLD","reason":"probe_unavailable"}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--volume", type=Path, default=Path("/workspace/nox"))
    parser.add_argument("--topology",type=Path)
    parser.add_argument("--approved-coder-port",type=int)
    parser.add_argument("--approved-coder-alias")
    args=parser.parse_args()
    optional=(args.topology,args.approved_coder_port,args.approved_coder_alias)
    if any(item is not None for item in optional) and not all(item is not None for item in optional):
        parser.error("coder probe needs topology, approved port and approved exact alias together")
    try:
        membership=bounded("/proc/self/cgroup")
        mounts=bounded("/proc/self/mountinfo",1024*1024)
        l=resource_limits(membership,mounts)
    except (OSError,ValueError):
        l={"cpu":{"status":"unknown","minimum":None},"memory":{"status":"unknown","minimum":None,"headroom_bytes":None}}
    try:
        l["cpu"]["affinity_cores"]=len(os.sched_getaffinity(0))
    except (AttributeError,OSError):
        l["cpu"]["affinity_cores"]=None
    l["cpu"]["host_logical_cores"]=os.cpu_count()
    try:
        l["memory"]["host_meminfo_bytes"]=meminfo(bounded("/proc/meminfo"))
    except (OSError,ValueError):
        l["memory"]["host_meminfo_bytes"]={}
    try:
        disk=shutil.disk_usage(args.volume)
        volume={"status":"measured","total_bytes":disk.total,"used_bytes":disk.used,"available_bytes":disk.free}
    except OSError:
        volume={"status":"unknown"}
    coder={"status":"NOT_RUN","reason":"no_explicit_approval_tuple"}
    if args.topology is not None:
        try:
            topo=json.loads(bounded(args.topology,1024*1024,reject_symlink=True))
            coder=probe(topo,args.approved_coder_port,args.approved_coder_alias,now=time.time())
        except (OSError,ValueError):
            coder={"status":"HOLD","reason":"topology_unavailable"}
    print(json.dumps({"schema":"nox.capacity_inventory.v1","observed_at_utc":utc_now(),
                      "cpu":l["cpu"],"memory":l["memory"],"volume":volume,"nvidia":gpu_inventory(),
                      "coder":coder,"admission_decision":"NOT_RUN"},ensure_ascii=False,sort_keys=True))
if __name__=="__main__":
    main()
