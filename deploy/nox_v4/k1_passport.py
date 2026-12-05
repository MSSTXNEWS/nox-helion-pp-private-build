#!/usr/bin/env python3
"""Read-only NOX hardware passport. Run on K1, not on the review workstation.

No package installation, service changes, cache drops, benchmarks, environment
dump, process command lines, network requests or model-file modification.
Only the selected JSON output file is written.
"""
import argparse
import datetime
import csv
import socket
import json
import os
import pathlib
import platform
import re
import shutil
import subprocess


def read(path, limit=65536):
    try:
        with pathlib.Path(path).open(errors='replace') as handle:
            value=handle.read(limit+1)
        return {'status':'OBSERVED','value':value[:limit],'truncated':len(value)>limit}
    except (OSError,ValueError) as exc:
        return {'status':'UNAVAILABLE','reason':type(exc).__name__}


def command(argv, timeout=15):
    if not shutil.which(argv[0]):
        return {'status':'UNAVAILABLE','reason':'executable_not_found','command':argv}
    try:
        result=subprocess.run(argv, capture_output=True, text=True, timeout=timeout, check=False)
        return {'status':'OBSERVED' if result.returncode==0 else 'COMMAND_FAILED',
                'command':argv,'exit_code':result.returncode,
                'stdout':result.stdout[:65536] if result.returncode==0 else ''}
    except subprocess.TimeoutExpired:
        return {'status':'TIMEOUT','command':argv,'timeout_seconds':timeout}
    except OSError as exc:
        return {'status':'UNAVAILABLE','command':argv,'reason':type(exc).__name__}


def meminfo():
    wanted={'MemTotal','MemAvailable','MemFree','Buffers','Cached','SwapCached',
            'SwapTotal','SwapFree','Shmem','Slab','SReclaimable','SUnreclaim','HugePages_Total','Hugepagesize'}
    try:
        return {k:v.strip() for line in pathlib.Path('/proc/meminfo').read_text().splitlines()
                for k,v in [line.split(':',1)] if k in wanted}
    except OSError:return {'status':'UNAVAILABLE'}


def cgroup_v2_snapshot(names):
    """Resolve this process inside visible cgroup2 mounts; do not assume mount root."""
    membership=read('/proc/self/cgroup',16384)
    mounts=read('/proc/self/mountinfo',262144)
    result={'membership':membership,'scope':'VISIBLE_NAMESPACE_ONLY',
            'resolved':False,'groups':[],'ancestry_complete':False,
            'ancestors_truncated':False,'effective_budget_status':'UNKNOWN_NOT_COMPUTED',
            'limitation':'Hidden host ancestors may impose additional limits.'}
    def unescape(value):
        return re.sub(r'\\([0-7]{3})',lambda m:chr(int(m.group(1),8)),value)
    member=None
    for line in membership.get('value','').splitlines():
        parts=line.split(':',2)
        if len(parts)==3 and parts[0]=='0' and parts[1]=='':member=parts[2]
    for line in mounts.get('value','').splitlines():
        left,separator,right=line.partition(' - ')
        fields=left.split()
        if not separator or not right.startswith('cgroup2 ') or len(fields)<5 or member is None:
            continue
        root=pathlib.PurePosixPath(unescape(fields[3]))
        point=pathlib.Path(unescape(fields[4]))
        try: relative=pathlib.PurePosixPath(member).relative_to(root)
        except ValueError:continue
        if '..' in relative.parts:continue
        target=point.joinpath(*relative.parts)
        if not target.is_dir():continue
        result.update(resolved=True,mount_root=str(root),mount_point=str(point),process_path=str(target))
        current=target
        for _ in range(64):
            result['groups'].append({'path':str(current),'kind':'SELF' if current==target else 'VISIBLE_ANCESTOR',
                                     'files':{name:read(current/name) for name in names}})
            if current==point:
                result['ancestry_complete']=True
                break
            current=current.parent
        if not result['ancestry_complete']:
            result['ancestors_truncated']=True
            result['limitation']='Visible cgroup ancestry exceeded collection depth. Effective budget is UNKNOWN; hidden host ancestors may add further limits.'
        break
    if not result['resolved']:
        result['fallback_mount_root_observation']={name:read(pathlib.Path('/sys/fs/cgroup')/name) for name in names}
        result['limitation']='Process cgroup2 could not be resolved. Mount-root files are observations only, not a proven effective budget; check v1 or delegated namespaces.'
    return result


GPU_QUERY=['nvidia-smi','--query-gpu=index,name,memory.total,memory.used,memory.free,driver_version,pci.bus_id','--format=csv,noheader,nounits']


def observed_gpu(snapshot):
    try:
        if snapshot.get('status')!='OBSERVED':
            return False
        for row in csv.reader(snapshot.get('stdout','').splitlines()):
            if len(row)==7 and row[1].strip() in {'Quadro RTX 8000','NVIDIA Quadro RTX 8000'}:
                # Nominal 48 GiB card, accounting for driver/ECC reservation.
                if 45000 <= int(row[2].strip()) <= 49152:
                    return True
    except (TypeError, ValueError):
        return False
    return False


def collect(workspace, label, expected_hostname=None):
    now=datetime.datetime.now(datetime.timezone.utc).isoformat()
    seed={'schema_version':'nox.hardware.passport.v1','captured_at_utc':now,'label':label,
          'benchmark':'NOT_RUN','target_identity':'UNVERIFIED'}
    if not expected_hostname:
        return {**seed,'status':'NOT_RUN','reason':'target_hostname_required'}
    if platform.system()!='Linux' or socket.gethostname().casefold()!=expected_hostname.casefold():
        return {**seed,'status':'NOT_RUN','reason':'target_hostname_mismatch'}
    gpu_basic=command(GPU_QUERY)
    if not observed_gpu(gpu_basic):
        return {**seed,'status':'UNAVAILABLE','reason':'target_gpu_unverified'}
    args=argparse.Namespace(workspace=workspace,label=label)
    try: affinity=sorted(os.sched_getaffinity(0))
    except (AttributeError,OSError):affinity=None
    cgroup_files=['cpu.max','cpu.stat','cpuset.cpus.effective','cpuset.mems.effective',
                  'memory.max','memory.high','memory.current','memory.peak','memory.stat',
                  'memory.events','memory.swap.max','memory.swap.current','memory.pressure',
                  'cpu.pressure','io.pressure','io.max','io.stat','pids.max','pids.current']
    cgroups=cgroup_v2_snapshot(cgroup_files)
    nodes={}
    for node in sorted(pathlib.Path('/sys/devices/system/node').glob('node[0-9]*')):
        nodes[node.name]={name:read(node/name,16384) for name in ('cpulist','distance','meminfo')}
    try:
        sv=os.statvfs(args.workspace)
        filesystem={'status':'OBSERVED','path':args.workspace,
                    'total_bytes':sv.f_blocks*sv.f_frsize,
                    'free_bytes':sv.f_bfree*sv.f_frsize,
                    'available_bytes':sv.f_bavail*sv.f_frsize,
                    'available_inodes':sv.f_favail}
    except OSError as exc:filesystem={'status':'UNAVAILABLE','reason':type(exc).__name__}
    gpu_extra=command(['nvidia-smi','--query-gpu=index,compute_cap,pcie.link.gen.current,pcie.link.gen.max,pcie.link.width.current,pcie.link.width.max,clocks.sm,clocks.mem,temperature.gpu,power.draw,power.limit','--format=csv,noheader,nounits'])
    payload={**seed,'status':'OBSERVED','target_identity':'LOCAL_HOSTNAME_AND_GPU_MATCH',
             'scope':'READ_ONLY_SNAPSHOT_NOT_BENCHMARK','os':{'system':platform.system(),'release':platform.release(),'machine':platform.machine(),'distribution':read('/etc/os-release',4096)},
             'cpu':{'os_logical_cpus':os.cpu_count(),'process_affinity_cpus':affinity,'lscpu':command(['lscpu','--json'])},
             'numa':nodes,'host_memory':meminfo(),'container_cgroup_v2':cgroups,
             'pressure':{name:read('/proc/pressure/'+name,4096) for name in ('cpu','memory','io')},
             'gpu':{'basic':gpu_basic,'details':gpu_extra,'topology':command(['nvidia-smi','topo','-m']),
                    'process_memory':command(['nvidia-smi','--query-compute-apps=pid,used_memory','--format=csv,noheader,nounits'])},
             'disk':{'workspace':filesystem,'block_devices':command(['lsblk','--json','--output','NAME,TYPE,SIZE,ROTA,TRAN,MODEL']),
                     'filesystem_options':command(['findmnt','--target',args.workspace,'--output','FSTYPE','--noheadings'])},
             'runtime_tools':{'cuda_compiler':command(['nvcc','--version']),
                              'serving_binary_presence':{name:bool(shutil.which(name)) for name in ('llama-server','llama-swap','vllm','strata')},
                              'python':platform.python_version()},
             'interpretation':['nvidia-smi CUDA capability is not the installed toolkit version.',
                               'This records the collector process cgroup/mount namespace. Run in the serving process namespace or verify equivalence before using it as a serving budget.',
                               'Host RAM and CPU count can exceed container cgroup/cpuset allowance.',
                               'Memory-mapped model pages still consume RAM/page cache and can count toward cgroup.',
                               'This snapshot does not measure DDR/PCIe bandwidth, model quality, latency or sustained free headroom.',
                               'Confirm the target GPU and instance before applying any profile.']}
    return payload


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output', help='Exclusive-create JSON path; absent means stdout')
    ap.add_argument('--workspace',default='/workspace',help='Filesystem to inspect, not recursively read')
    ap.add_argument('--label',default='K1_TARGET_TO_VERIFY')
    ap.add_argument('--expect-hostname',help='Exact hostname from trusted K1 inventory; label is not identity')
    args=ap.parse_args()
    payload=collect(args.workspace,args.label,args.expect_hostname)
    if args.output and payload['status']!='OBSERVED':
        print(json.dumps(payload,ensure_ascii=False))
        return 2
    result=json.dumps(payload,ensure_ascii=False,indent=2)+'\n'
    if args.output:
        target=pathlib.Path(args.output)
        with target.open('x',encoding='utf-8') as f:f.write(result)
        print(str(target.resolve()))
    else:print(result,end='')
    return 0 if payload['status']=='OBSERVED' else 2


if __name__=='__main__':raise SystemExit(main())

