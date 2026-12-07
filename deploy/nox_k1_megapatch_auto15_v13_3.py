#!/usr/bin/env python3
"""NOX v13.3 additive native AUTO15 launcher. One incumbent owner, no shadow queues.

--apply: physical 15-process Supervisor fleet, then guarded NOX core service
restart if the native owner attests an idle/no-lease state.  A fleet PID is not
proof of a completed TaskID. No host reboot, deletions, weight swaps, downloads,
COMBANK/S03 writes, blanket supervisor restart, or privileged policy change.
"""
from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import hashlib
import importlib.util
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT=Path('/workspace/nox')
CHECKOUT=ROOT/'control_repo'
STATE=ROOT/'state'
REPORTS=ROOT/'control_reports'
RECEIPT=REPORTS/'NOX_AUTO15_MEGA_V13_3.json'
LOCK=STATE/'nox_auto15_v13_3.lock'
SCHEMA='nox.auto15.megapatch.v13.3'
PINNED={
 'deploy/nox_auto15_native_megafleet_v12_8.py':'313f798177fdb3c98781ccf0f1487635f52f4282',
 'deploy/nox_megarelease_v12_12.py':'3ca458f2fd71d531863b0f641957b17be97a9616',
 'deploy/nox_supercode_v12_contract.json':'d8c0dce6d8be7173b8767b00b2b96c66a392f725',
}
SERVICES=('nox_autonomic_a_v12','nox_autonomic_b_v12','nox_autonomic_c_v12',
          'nox_selfmodel_v1','nox_metacognition_v12')
STOP_NAMES=('STOP','STOP_ALL','stop.active','stop_global','NOX_STOP','owner_stop.active')
MAX_SNAPSHOT_AGE_S=30
MIN_DISK_FREE_GIB=5.0
MIN_RAM_AVAILABLE_GIB=1.5

class Hold(RuntimeError):pass

def utc():return dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')
def sha(raw):return hashlib.sha256(raw).hexdigest()

def regular(path,maximum=1_000_000):
    if path.is_symlink():raise Hold('HOLD_SYMLINK:'+path.name)
    fd=os.open(str(path),os.O_RDONLY|getattr(os,'O_NOFOLLOW',0))
    with os.fdopen(fd,'rb') as f:
        s=os.fstat(f.fileno())
        if not stat.S_ISREG(s.st_mode) or s.st_size>maximum:raise Hold('HOLD_FILE_KIND_OR_SIZE:'+path.name)
        content=f.read(maximum+1)
    if len(content)>maximum:raise Hold('HOLD_SOURCE_SIZE:'+path.name)
    return content

def write_receipt(data):
    if not REPORTS.is_dir() or REPORTS.is_symlink() or RECEIPT.is_symlink():
        raise Hold('HOLD_REPORT_DIRECTORY')
    fd,tmp=tempfile.mkstemp(prefix='.nox-mega-v133-',dir=str(REPORTS))
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f:
            json.dump(data,f,ensure_ascii=False,sort_keys=True,allow_nan=False)
            f.write('\n');f.flush();os.fsync(f.fileno())
        os.chmod(tmp,0o600);os.replace(tmp,RECEIPT)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def stop_check():
    if STATE.is_symlink() or not STATE.is_dir():raise Hold('HOLD_STATE_PATH')
    if any((STATE/name).exists() for name in STOP_NAMES):raise Hold('HOLD_STOP_ACTIVE')

def pin_sources():
    if ROOT.is_symlink() or ROOT.resolve()!=ROOT or not (CHECKOUT/'.git').is_dir():
        raise Hold('HOLD_K1_CHECKOUT')
    manifest={}
    for rel,expected in PINNED.items():
        path=CHECKOUT/rel
        if not path.is_file() or path.is_symlink():raise Hold('HOLD_SOURCE_MISSING:'+rel)
        tree=subprocess.run(['git','-C',str(CHECKOUT),'rev-parse','--verify','HEAD:'+rel],
                            capture_output=True,text=True,timeout=12,check=False)
        blob=subprocess.run(['git','-C',str(CHECKOUT),'hash-object','--no-filters',str(path)],
                            capture_output=True,text=True,timeout=12,check=False)
        if tree.returncode or blob.returncode or tree.stdout.strip()!=expected or blob.stdout.strip()!=expected:
            raise Hold('HOLD_GIT_SHA_DRIFT:'+rel)
        manifest[rel]=expected
    return manifest

def supervisor():
    p=subprocess.run(['supervisorctl','status'],capture_output=True,text=True,
                     timeout=15,check=False,stdin=subprocess.DEVNULL)
    if p.returncode:raise Hold('HOLD_SUPERVISOR_UNAVAILABLE')
    results={}
    for line in p.stdout.splitlines():
        fields=line.split()
        if len(fields)>1:results[fields[0]]=fields[1]
    return results

def resource_preflight():
    disk=shutil.disk_usage(ROOT).free/2**30
    ram=[]
    try:
        m=Path('/sys/fs/cgroup')
        lim=(m/'memory.max').read_text().strip()
        if lim!='max':ram.append(max(0,(int(lim)-int((m/'memory.current').read_text().strip()))/2**30))
    except (OSError,ValueError):pass
    try:
        mem=next(x for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:'))
        ram.append(int(mem.split()[1])/2**20)
    except (OSError,ValueError,StopIteration,IndexError):pass
    free=min(ram) if ram else None
    if disk<MIN_DISK_FREE_GIB or free is None or free<MIN_RAM_AVAILABLE_GIB:
        raise Hold('HOLD_DISK_OR_RAM_RESERVE')
    return {'free_disk_gib':round(disk,2),'available_ram_gib':round(free,2)}

def load_existing_fleet():
    path=CHECKOUT/'deploy/nox_auto15_native_megafleet_v12_8.py'
    spec=importlib.util.spec_from_file_location('nox_existing_native_fleet_v12_8',str(path))
    if spec is None or spec.loader is None:raise Hold('HOLD_FLEET_IMPORT')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module

def validated_owner_snapshot(fleet):
    try:
        owner=fleet.valid_owner()
        snap=owner.read_attested_snapshot()
    except (OSError,ValueError,ImportError,AttributeError,fleet.Hold) as e:
        raise Hold('HOLD_OWNER_NOT_ATTESTED:'+type(e).__name__)
    if not isinstance(snap,dict) or snap.get('schema')!='nox.owner-auto15.v12':
        raise Hold('HOLD_OWNER_SNAPSHOT_SCHEMA')
    checks=('native_attested','queue_is_incumbent','owner_cas_healthy',
            'stop_healthy','s03_healthy','combank_healthy')
    if any(snap.get(k) is not True for k in checks):raise Hold('HOLD_OWNER_COMPONENT_HEALTH')
    if snap.get('stop_active') is not False:raise Hold('HOLD_OWNER_STOP_ACTIVE_OR_UNKNOWN')
    if not isinstance(snap.get('sample_age_s'),(int,float)) or not 0<=snap['sample_age_s']<=MAX_SNAPSHOT_AGE_S:
        raise Hold('HOLD_STALE_OWNER_SNAPSHOT')
    if snap.get('chat_state')!='IDLE' or snap.get('chat_idle_stable_pulses',0)<3:
        raise Hold('HOLD_CHAT_NOT_IDLE')
    leases=snap.get('active_leases')
    if not isinstance(leases,list) or leases:raise Hold('HOLD_ACTIVE_NATIVE_LEASES')
    for key in ('owner_epoch','stop_epoch','queue_revision'):
        if type(snap.get(key)) is not int or snap[key]<=0:
            raise Hold('HOLD_OWNER_EPOCH_INVALID')
    return {'owner_epoch':snap['owner_epoch'],'stop_epoch':snap['stop_epoch'],
            'queue_revision':snap['queue_revision'],'active_leases':0,
            'chat_state':'IDLE','sample_age_s':snap['sample_age_s']}

def guarded_core_restart(fleet,report):
    # Only NOX core services. Never restart the poller, GPU server, S03, COMBANK or host.
    approved=validated_owner_snapshot(fleet)
    status=supervisor()
    if any(status.get(n)!='RUNNING' for n in SERVICES):raise Hold('HOLD_CORE_SERVICES_NOT_ALL_RUNNING')
    report['core_restart_before']=dict((n,status[n]) for n in SERVICES)
    for name in SERVICES:
        stop_check()
        validated_owner_snapshot(fleet)  # fresh owner permit: no native leases before each restart
        proc=subprocess.run(['supervisorctl','restart',name],capture_output=True,text=True,
                            timeout=36,check=False,stdin=subprocess.DEVNULL)
        if proc.returncode:raise Hold('HOLD_SERVICE_RESTART:'+name)
        st=supervisor()
        if st.get(name)!='RUNNING':raise Hold('HOLD_SERVICE_RESTART_HEALTH:'+name)
        report.setdefault('core_restarted_services',[]).append(name)
    validated_owner_snapshot(fleet)
    report['core_restart_after']=dict((n,supervisor().get(n)) for n in SERVICES)
    report['owner_at_reboot_gate']=approved
    return True

def fleet_summary(fleet):
    summary=fleet.monitor_sample()
    pids=summary.get('physical_worker_pids_verified')
    if pids!=15 or summary.get('physically_running_native_gated_workers')!=15:
        raise Hold('HOLD_15_PHYSICAL_PIDS_NOT_VERIFIED')
    w=summary.get('worker_states')
    if not isinstance(w,list) or len(w)!=15 or len({i.get('pid') for i in w})!=15:
        raise Hold('HOLD_WORKER_DUPLICATE_OR_MISSING')
    return summary

def apply():
    report={'schema':SCHEMA,'time_utc':utc(),'status':'HOLD_UNKNOWN',
            'native_combank_accepted':False,'host_rebooted':False,
            'backup_created':False,'new_queue_created':False,'models_downloaded':False,
            's03_changed':False,'system_restarted':False,
            'worker_pids_verified':0,'native_task_ids_accepted':0}
    try:
        stop_check();report['source_pins']=pin_sources();report['resources']=resource_preflight()
        report['supervisor_before_count']=len(supervisor())
        fleet=load_existing_fleet()
        stop_check()
        # The existing native installer owns its exact Supervisor configuration and PID validation.
        installed=fleet.install()
        report['existing_installer_status']=installed.get('status')
        if installed.get('status')!='15_NATIVE_GATED_WORKER_PIDS_VERIFIED':
            raise Hold('HOLD_FLEET_INSTALL:'+str(installed.get('status')))
        stop_check();summary=fleet_summary(fleet)
        report['worker_pids_verified']=summary['physical_worker_pids_verified']
        report['task_id_claims_from_heartbeats']=summary['owner_started_task_ids_from_local_heartbeats']
        report['native_combank_independent_readback']='NOT_ATTESTED'
        # Existing workers will continue through native owner if it is available; no task IDs minted here.
        report['status']='15_PHYSICAL_PROCESSES_VERIFIED_OWNER_UNCONFIRMED'
        write_receipt(report)
        # A core service restart is permitted only with an independently attested idle OwnerPort.
        try:
            guarded_core_restart(fleet,report)
            report['system_restarted']=True
            report['status']='CORE_RESTARTED_AND_15_PHYSICAL_PIDS_VERIFY_PENDING'
            stop_check();summary=fleet_summary(fleet)
            report['worker_pids_verified']=summary['physical_worker_pids_verified']
            report['task_id_claims_from_heartbeats']=summary['owner_started_task_ids_from_local_heartbeats']
            report['status']='15_NATIVE_GATED_WORKERS_AND_CORE_RESTARTED_NO_TASK_ACCEPTANCE_CLAIM'
        except Hold as e:
            report['core_restart_hold']=str(e)
            report['status']='15_PHYSICAL_WORKERS_CORE_RESTART_HELD'
    except (Hold,OSError,ValueError,TypeError,subprocess.TimeoutExpired) as e:
        report['hold_reason']=str(e) if isinstance(e,Hold) else type(e).__name__
        report['status']='HOLD'
    try:write_receipt(report)
    except (Hold,OSError):pass
    print(json.dumps(report,ensure_ascii=False,sort_keys=True))
    return 0 if report['status']=='15_NATIVE_GATED_WORKERS_AND_CORE_RESTARTED_NO_TASK_ACCEPTANCE_CLAIM' else 75

def status_probe():
    report={'schema':SCHEMA,'time_utc':utc(),'mode':'READ_ONLY',
            'native_combank_accepted':False}
    try:
        fleet=load_existing_fleet()
        report['fleet']=fleet_summary(fleet)
        report['state']='15_PIDS_OBSERVED_NO_COMBANK_INFERENCE'
    except (Hold,OSError,TypeError,ValueError) as ex:
        report['state']='NOT_ATTESTED'
        report['reason']=str(ex) if isinstance(ex,Hold) else type(ex).__name__
    return report

def selftest():
    # Pure checks must not touch the actual server.
    assert len(SERVICES)==5 and 'nox_control_poll' not in SERVICES
    assert len(PINNED)==3 and all(re.fullmatch('[a-f0-9]{40}',v) for v in PINNED.values())
    assert len(STOP_NAMES)>=5
    assert MIN_DISK_FREE_GIB>=5
    with tempfile.TemporaryDirectory() as d:
        global REPORTS,RECEIPT
        old_reports,old_receipt=REPORTS,RECEIPT
        try:
            REPORTS=Path(d);RECEIPT=REPORTS/'test.json'
            write_receipt({'schema':SCHEMA,'native_combank_accepted':False})
            assert json.loads(regular(RECEIPT))['native_combank_accepted'] is False
        finally:REPORTS,RECEIPT=old_reports,old_receipt
    return {'selftest':'PASS_PURE_GATES','K1':'NOT_PROBED'}

def main(argv=None):
    a=argparse.ArgumentParser()
    g=a.add_mutually_exclusive_group(required=True)
    g.add_argument('--apply',action='store_true')
    g.add_argument('--status',action='store_true')
    g.add_argument('--selftest',action='store_true')
    args=a.parse_args(argv)
    if args.selftest:print(json.dumps(selftest()));return 0
    if args.status:print(json.dumps(status_probe(),ensure_ascii=False));return 0
    if not STATE.is_dir() or LOCK.is_symlink():
        print(json.dumps({'status':'HOLD_LOCK_OR_STATE'}));return 75
    fd=os.open(str(LOCK),os.O_RDWR|os.O_CREAT|getattr(os,'O_NOFOLLOW',0),0o600)
    with os.fdopen(fd,'a+') as handle:
        try:fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            print(json.dumps({'status':'HOLD_PARALLEL_ACTIVATION'}));return 75
        return apply()

if __name__=='__main__':raise SystemExit(main())
