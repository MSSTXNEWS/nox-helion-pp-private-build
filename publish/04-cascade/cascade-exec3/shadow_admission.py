"""Read-only NOX GPU admission shadow; never enqueues, switches GPUs, or loads a model."""
import argparse
import json
import os
import re
import stat
import subprocess
import time
from pathlib import Path
from budget import Budget, Device

GPU=re.compile(r"GPU-[a-fA-F0-9]{8}(?:-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}\Z")
ADVISOR=re.compile(r"[a-zA-Z0-9_.-]{1,80}\Z")
COMMAND=("nvidia-smi","--query-gpu=uuid,memory.total,memory.free","--format=csv,noheader,nounits")
MAX_TOPO=1 << 20

def read_topology(path):
    flags=os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC
    with os.fdopen(os.open(path,flags),"rb") as f:
        mode=os.fstat(f.fileno())
        if not stat.S_ISREG(mode.st_mode) or mode.st_size>MAX_TOPO:
            raise ValueError("invalid_topology_file")
        raw=f.read(MAX_TOPO+1)
    if len(raw)>MAX_TOPO:
        raise ValueError("topology_too_large")
    return json.loads(raw)

def parse_devices(output, sampled_at):
    devices=[]
    names=set()
    if not isinstance(output,str) or len(output)>32768:
        raise ValueError("invalid_gpu_telemetry")
    for line in output.splitlines():
        if not line.strip():
            continue
        row=[v.strip() for v in line.split(",")]
        if len(row)!=3 or not GPU.fullmatch(row[0]) or len(devices)>=128:
            raise ValueError("invalid_gpu_telemetry")
        name, total, free=row
        name=name.lower()
        if name in names or not all(re.fullmatch(r"[0-9]{1,8}",x) for x in (total,free)):
            raise ValueError("invalid_gpu_telemetry")
        names.add(name)
        total,free=int(total),int(free)
        if not (0 <= free <= total and total>0):
            raise ValueError("invalid_gpu_telemetry")
        devices.append(Device(name,total,free,sampled_at))
    if not devices:
        raise ValueError("no_gpu_telemetry")
    return devices

def cap_from_environment(value):
    if value is None:
        return None
    if not re.fullmatch(r"[0-9]{1,6}(?:[.][0-9]{1,3})?",value):
        raise ValueError("invalid_nox_vram_cap")
    whole,_,fraction=value.partition(".")
    cap=int(whole)*1024+int(fraction.ljust(3,"0"))*1024//1000
    if cap==0:
        raise ValueError("invalid_nox_vram_cap")
    return cap

def inspect(advisor, gpu, required_mib, topology, *, cap=None, margin=1024, topology_age=300,
        clock=time.monotonic, wall=time.time, runner=subprocess.run):
    result={"schema":"nox.admission-shadow.v1","mode":"shadow","enqueued":False}
    def out(status,reason,**details):
        return dict(result,status=status,reason=reason,**details)
    if not isinstance(advisor,str) or not ADVISOR.fullmatch(advisor):
        return out("HOLD","invalid_advisor")
    if not isinstance(gpu,str) or not GPU.fullmatch(gpu):
        return out("HOLD","explicit_gpu_uuid_required")
    gpu=gpu.lower()
    if type(topology) is not dict:
        return out("HOLD","invalid_topology")
    ts=topology.get("ts")
    seen_now=wall()
    if type(ts) not in (int,float) or not (0 <= ts <= seen_now) or seen_now-ts>topology_age:
        return out("HOLD","stale_or_missing_topology")
    advisors=topology.get("advisors")
    entry=advisors.get(advisor) if isinstance(advisors,dict) else None
    if not isinstance(entry,dict) or entry.get("status")!="up":
        return out("HOLD","advisor_not_up")
    if (entry.get("kind"),entry.get("via"))!=("swap","swap"):
        return out("HOLD","unsupported_runtime_path")
    # brain_boot vram_gb is a file-size/parameter estimate, not the full runtime reservation.
    if type(required_mib) is not int or not (1 <= required_mib <= (1 << 24)):
        return out("HOLD","full_runtime_footprint_required")
    if cap is not None and (type(cap) is not int or cap<1):
        return out("HOLD","invalid_nox_vram_cap")
    sampled_at=clock()
    try:
        proc=runner(COMMAND,check=True,capture_output=True,text=True,timeout=3)
        samples=parse_devices(proc.stdout,sampled_at)
    except (OSError,ValueError,subprocess.SubprocessError):
        return out("HOLD","gpu_telemetry_unavailable")
    sample=next((x for x in samples if x.name==gpu),None)
    if sample is None:
        return out("HOLD","selected_gpu_not_observed")
    if clock()-sampled_at>5:
        return out("HOLD","gpu_telemetry_stale")
    try:
        budget=Budget(margin_mib=margin,clock=clock)
        budget.update(samples)
        # This isolated ticket never owns real GPU resources or survives the call.
        lease=budget.reserve(required_mib,eligible=[gpu],deadline=clock()+1,cap_mib=cap)
    except (ValueError,TypeError):
        return out("HOLD","invalid_admission_inputs")
    if lease is None and clock()-sampled_at>5:
        return out("HOLD","gpu_telemetry_stale")
    return out("WOULD_FIT" if lease else "WOULD_WAIT",
               "snapshot_estimate" if lease else "insufficient_snapshot_headroom",
               total_mib=sample.total_mib,free_mib=sample.free_mib,required_mib=required_mib)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--advisor",required=True)
    parser.add_argument("--gpu-uuid",required=True)
    parser.add_argument("--required-mib",required=True,type=int,help="total additional runtime footprint, incl. KV and scratch")
    parser.add_argument("--topology",type=Path,default=Path(os.environ.get("NOX_TOPOLOGY") or (
        Path(os.environ.get("NOX_ROOT","/workspace/nox"))/"state/nox_topology.json")))
    args=parser.parse_args()
    try:
        cap=cap_from_environment(os.environ.get("NOX_VRAM_GB"))
    except ValueError:
        print(json.dumps({"schema":"nox.admission-shadow.v1","mode":"shadow","enqueued":False,
                          "status":"HOLD","reason":"invalid_nox_vram_cap"},separators=(",",":")))
        return 2
    try:
        topology=read_topology(args.topology)
    except (OSError,ValueError,RecursionError):
        topology=None
    result=inspect(args.advisor,args.gpu_uuid,args.required_mib,topology,cap=cap)
    print(json.dumps(result,separators=(",",":")))
    return 2 if result["status"]=="HOLD" else 0

if __name__=="__main__":
    raise SystemExit(main())
