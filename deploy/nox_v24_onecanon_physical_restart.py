#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""NOX HELION OnePrint v24: V23 passport handoff + guarded live K1 activation.

This is the execution driver, NOT a second OwnerPort, queue, model broker,
reviewer, COMBANK or S03. It reuses pinned incumbent installers and services.
The driver refuses host-wide restart when queue/poller state is not attested.
A physical PID does not imply an accepted TaskID or autonomous self-rewrite.
"""
from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

SCHEMA = 'nox.onecanon.v23.execution.v24'
ROOT = Path('/workspace/nox')
REPO = ROOT / 'control_repo'
STATE = ROOT / 'state'
REPORTS = ROOT / 'control_reports'
WORK = STATE / 'nox_v24_oneprint'
LOCK = WORK / 'oneprint.lock'
REPORT = REPORTS / 'NOX_V24_ONEPRINT_NATIVE.json'
V23 = WORK / 'NOX_HELION_ONECANON_V23_PRINT.py'
V23_SHA = 'dcb3acbaba27f53bd175b5257855aecc146dc26f79cd255b39037247118014c3'
V23_DRIVE_FILE_ID = '1uU4znafbzwERToqOkzABByupB7v7yFNx'
V23_DRIVE_FOLDER_ID = '1ewQ-R7z33fN0fKoMNNuFzv1_3rCEP96v'
V23_SIZE = 4514882
SELF = 'deploy/nox_v24_onecanon_physical_restart.py'
V136 = 'deploy/nox_v136_auto15_native_24x7.py'
V133 = 'deploy/nox_k1_megapatch_auto15_v13_3.py'
V20 = 'deploy/nox_v20_onecanon.py'
V21 = 'deploy/nox_v21_supercode_bridge.py'
FLEET = 'deploy/nox_auto15_native_megafleet_v12_8.py'
DRIVE = 'deploy/nox_auto15_private_receipt_v12.py'
REG = 'deploy/nox_supercode_v12_contract.json'
PINS = {
    V136: '18511bb6d3b0f5837a9412da2782e043b9ea5a17',
    V133: 'cfb7ff4766248fb5c5818f9c069adac148e2f68c',
    V20: '571f887fefa081ec12ff32aacd6898dfdea9403a',
    V21: 'a0af7fc4c0893c17368569ca0a8c856835745600',
    FLEET: '313f798177fdb3c98781ccf0f1487635f52f4282',
    DRIVE: '8cc9e2f9cbbb003d5912539717478b51df541dc2',
    REG: 'd8c0dce6d8be7173b8767b00b2b96c66a392f725',
}
STOP = ('STOP', 'STOP_ALL', 'stop.active', 'stop_global',
        'NOX_STOP', 'owner_stop.active')
NO_RESTART = ('nox_control_poll', 'nox_gpu_owner_v1', 'nox_dispatch_brain',
              'nox_selfwork', 'nox_coder30b', 'nox_s03_memory_service', 'nox_combank')
MAX_APPLY_SECONDS = 780

class Hold(RuntimeError):
    pass

def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def raw_regular(path: Path, limit: int = 5_000_000):
    if path.is_symlink() or not path.is_file():
        raise Hold('HOLD_UNTRUSTED_FILE:' + str(path))
    fd = os.open(path, os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0))
    with os.fdopen(fd, 'rb') as f:
        st = os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_size > limit:
            raise Hold('HOLD_FILE_KIND_OR_SIZE:' + str(path))
        return f.read(limit+1)

def atomic_report(path, data):
    if path.is_symlink() or path.parent.is_symlink() or not path.parent.is_dir():
        raise Hold('HOLD_REPORT_PATH')
    fd, temp = tempfile.mkstemp(prefix='.nox-v24-', dir=str(path.parent))
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, sort_keys=True, allow_nan=False)
            f.write('\n'); f.flush(); os.fsync(f.fileno())
        os.chmod(temp, 0o600)
        os.replace(temp, path)
        dirfd = os.open(path.parent, os.O_RDONLY)
        try: os.fsync(dirfd)
        finally: os.close(dirfd)
    finally:
        if os.path.lexists(temp): os.unlink(temp)

def run(cmd, limit=15, cwd=None):
    try:
        p = subprocess.run(cmd, check=False, stdin=subprocess.DEVNULL,
                           text=True, capture_output=True, timeout=limit,
                           cwd=str(cwd) if cwd else None,
                           env=dict(os.environ, GIT_TERMINAL_PROMPT='0'))
    except subprocess.TimeoutExpired:
        raise Hold('HOLD_TIMEOUT_POSSIBLE_EFFECT:' + str(cmd[0]))
    except OSError:
        raise Hold('HOLD_COMMAND_UNAVAILABLE:' + str(cmd[0]))
    return p

def git(*args):
    p = run(['git','-C',str(REPO),*args], 20)
    if p.returncode: raise Hold('HOLD_GIT_COMMAND:' + args[0])
    return p.stdout.strip()

def source_gate():
    for directory in (ROOT, STATE, REPORTS, REPO, REPO/'.git'):
        if directory.is_symlink() or not directory.is_dir():
            raise Hold('HOLD_NOT_NATIVE_K1:' + str(directory))
    if os.geteuid() != 0:
        raise Hold('HOLD_ROOT_REQUIRED_FOR_SUPERVISOR')
    branch = git('symbolic-ref','--quiet','--short','HEAD')
    if branch != 'ops-activate': raise Hold('HOLD_BRANCH_NOT_OPS_ACTIVATE')
    pinned = {}
    for rel, expected in PINS.items():
        path = REPO / rel
        if git('rev-parse','--verify','HEAD:'+rel) != expected or \
           git('hash-object','--no-filters',str(path)) != expected:
            raise Hold('HOLD_SOURCE_SHA_DRIFT:' + rel)
        pinned[rel] = expected
    own = REPO / SELF
    if own.is_symlink() or not own.is_file(): raise Hold('HOLD_SELF_NOT_COMMITTED')
    tree = git('rev-parse','--verify','HEAD:'+SELF)
    if git('hash-object','--no-filters',str(own)) != tree:
        raise Hold('HOLD_SELF_SHA_DRIFT')
    return {'branch':branch,'self_blob':tree,'pins':pinned}

def stop_markers():
    return [str(base/marker) for base in (ROOT,STATE)
            for marker in STOP if os.path.lexists(base/marker)]

def free_resources():
    s = os.statvfs(str(ROOT))
    disk = s.f_bavail*s.f_frsize/2**30
    ram=[]
    try:
        cap=Path('/sys/fs/cgroup/memory.max').read_text().strip()
        used=int(Path('/sys/fs/cgroup/memory.current').read_text().strip())
        if cap.isdigit():ram.append(max(0,(int(cap)-used)/2**30))
    except (OSError,ValueError): pass
    try:
        for line in Path('/proc/meminfo').read_text().splitlines():
            if line.startswith('MemAvailable:'):
                ram.append(int(line.split()[1])/2**20)
                break
    except (OSError,ValueError,IndexError): pass
    return {'disk_gib':round(disk,3), 'ram_gib':round(min(ram),3) if ram else None,
            'free_inodes':s.f_favail}

def supervisor():
    p = run(['supervisorctl','status'], 15)
    if p.returncode: raise Hold('HOLD_SUPERVISOR_STATUS')
    states={}
    for line in p.stdout[:300_000].splitlines():
        columns=line.split()
        if len(columns)>=2:states[columns[0]]=columns[1]
    return states

def import_pinned(rel, name):
    if rel not in PINS: raise Hold('HOLD_UNPINNED_IMPORT')
    src=REPO/rel
    if src.is_symlink() or not src.is_file(): raise Hold('HOLD_IMPORT_SOURCE')
    if git('rev-parse','--verify','HEAD:'+rel)!=PINS[rel] or \
       git('hash-object','--no-filters',str(src))!=PINS[rel]:
        raise Hold('HOLD_UNPINNED_RUNTIME_IMPORT:' + rel)
    spec=importlib.util.spec_from_file_location(name,str(src))
    if not spec or not spec.loader: raise Hold('HOLD_IMPORT_SPEC')
    module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module

def owner_snapshot():
    try:
        fleet=import_pinned(FLEET,'nox_v24_pinned_fleet')
        owner=fleet.valid_owner()
        snap=owner.read_attested_snapshot()
        if type(snap) is not dict or snap.get('schema')!='nox.owner-auto15.v12':
            raise Hold('HOLD_OWNER_SCHEMA')
        for fld in ('native_attested','queue_is_incumbent','owner_cas_healthy',
                    'stop_healthy','s03_healthy','combank_healthy'):
            if snap.get(fld) is not True:raise Hold('HOLD_OWNER_COMPONENT:' + fld)
        if snap.get('stop_active') is not False:raise Hold('HOLD_OWNER_STOP')
        age=snap.get('sample_age_s')
        if type(age) not in (int,float) or not 0<=age<=30:
            raise Hold('HOLD_STALE_OWNER_SNAPSHOT')
        if not isinstance(snap.get('active_leases'),list):
            raise Hold('HOLD_OWNER_LEASE_LIST_UNKNOWN')
        return snap
    except Hold:raise
    except Exception as e:
        raise Hold('HOLD_NATIVE_OWNER_UNAVAILABLE:' + type(e).__name__)

def safe_owner_for_restart():
    s=owner_snapshot()
    if s['active_leases']:raise Hold('HOLD_ACTIVE_LEASES')
    if s.get('chat_state')!='IDLE' or type(s.get('chat_idle_stable_pulses')) is not int \
       or s['chat_idle_stable_pulses']<3:
        raise Hold('HOLD_FOREGROUND_CHAT_ACTIVE')
    for fld in ('owner_epoch','stop_epoch','queue_revision'):
        if type(s.get(fld)) is not int or s[fld]<1:
            raise Hold('HOLD_OWNER_EPOCH_INVALID')
    return {'owner_epoch':s['owner_epoch'],'stop_epoch':s['stop_epoch'],
            'queue_revision':s['queue_revision'], 'chat_state':'IDLE',
            'leases':0,'sample_age_s':s['sample_age_s']}

def status_probe():
    r={'mode':'READ_ONLY','at':utc(),'root':str(ROOT),
       'physical_15_verified':False,'original_15_accepted':'UNKNOWN',
       'combank_accepted':'UNKNOWN','s03_replay':'UNKNOWN'}
    if not ROOT.is_dir():
        r['status']='NOT_ON_K1';return r
    r['resources']=free_resources();r['stop']=stop_markers()
    try:
        states=supervisor()
        r['supervisor_total']=len(states)
        r['auto15_running_supervisor']=sum(states.get('nox_auto15_exec_%02d'%j)=='RUNNING' for j in range(1,16))
        r['services']={n:states.get(n,'ABSENT') for n in ('nox_control_poll','nox_dispatch_brain','nox_selfwork',
                          'nox_coder30b','nox_cascade','nox_selfmodel_v1','nox_metacognition_v12',
                          'nox_onecanon_c08_proposer_v21')}
    except Hold as e:r['supervisor_hold']=str(e)
    try:
        fleet=import_pinned(FLEET,'nox_v24_fleet_probe')
        sample=fleet.monitor_sample()
        r['physical_15_verified']=(sample.get('physical_worker_pids_verified')==15
                                   and sample.get('physically_running_native_gated_workers')==15)
        r['native_owner_receipts_claimed_from_worker_reports']=sample.get('local_owner_receipt_claim_count')
    except Exception as e:r['fleet_hold']=type(e).__name__
    try:
        snap=owner_snapshot()
        r['owner']={'native_bound':True,'leases':len(snap['active_leases']),
                    'stop_epoch':snap.get('stop_epoch'),'sample_age_s':snap.get('sample_age_s')}
    except Hold as e:r['owner']={'native_bound':False,'reason':str(e)}
    if V23.exists() and not V23.is_symlink():
        r['v23_on_k1_sha_match']=sha(raw_regular(V23))==V23_SHA
    else:r['v23_on_k1_sha_match']=False
    r['status']='OBSERVED_WITH_UNPROVEN_PRODUCTION_ACCEPTANCE'
    return r

def require_action_budget():
    if stop_markers():raise Hold('HOLD_STOP_ACTIVE')
    r=free_resources()
    if r['disk_gib']<5 or r['ram_gib'] is None or r['ram_gib']<1.5:
        raise Hold('HOLD_MIN_RESERVE_DISK_5G_RAM_1_5G')
    return r

def synchronize_v23():
    """Use only already approved personal Drive OAuth; never request credentials."""
    if V23.exists():
        if sha(raw_regular(V23))!=V23_SHA:raise Hold('HOLD_V23_EXISTING_MISMATCH')
        return {'state':'ALREADY_PRESENT_VERIFIED','sha256':V23_SHA}
    receiver=import_pinned(DRIVE,'nox_v24_personal_drive')
    remote,reason=receiver.existing_personal_remote()
    if not remote:return {'state':'HOLD_'+reason,'v23_k1_file':False}
    if not shutil.which('rclone'):return {'state':'HOLD_RCLONE_NOT_INSTALLED'}
    if WORK.is_symlink() or not WORK.is_dir():raise Hold('HOLD_WORK_DIRECTORY')
    tmp=WORK/('.v23-'+str(os.getpid())+'.tmp')
    if tmp.exists() or tmp.is_symlink():raise Hold('HOLD_TEMP_COLLISION')
    cmd=['rclone','copyto',remote['remote']+':NOX_HELION_ONECANON_V23_PRINT.py',
         str(tmp),'--drive-root-folder-id='+V23_DRIVE_FOLDER_ID,
         '--retries','1','--low-level-retries','1']
    try:
        p=subprocess.run(cmd,stdin=subprocess.DEVNULL,capture_output=True,
                         timeout=90,env=dict(os.environ,RCLONE_CONFIG=remote['conf']))
        if p.returncode:return {'state':'HOLD_V23_REMOTE_READ','rclone_rc':p.returncode}
        raw=raw_regular(tmp,5_000_000)
        if len(raw)!=V23_SIZE or sha(raw)!=V23_SHA:raise Hold('HOLD_V23_SHA_OR_LENGTH')
        os.chmod(tmp,0o600);os.replace(tmp,V23)
    except subprocess.TimeoutExpired:raise Hold('HOLD_V23_DOWNLOAD_UNKNOWN')
    finally:
        if tmp.exists():tmp.unlink()
    return {'state':'DOWNLOADED_SHA_VERIFIED','sha256':V23_SHA,'bytes':V23_SIZE}

def step(label, argv, seconds, report, deadline):
    if time.monotonic()+seconds+5>deadline:
        report['actions'].append({'step':label,'state':'HOLD_APPLY_TIME_BUDGET'})
        return False
    try:
        require_action_budget()
        p=run(argv,seconds,cwd=ROOT)
        result={'step':label,'returncode':p.returncode,
                'output_sha256':sha(p.stdout.encode()),
                'stderr_sha256':sha(p.stderr.encode()),
                'status':'COMPLETED_RC0_NOT_PRODUCTION_PASS' if p.returncode==0 else 'HOLD_NONZERO'}
        report['actions'].append(result)
        atomic_report(REPORT,report)
        return p.returncode==0
    except Hold as e:
        report['actions'].append({'step':label,'status':str(e),'uncertain_effect':True})
        atomic_report(REPORT,report)
        return False

def apply():
    source=source_gate()
    if stop_markers():raise Hold('HOLD_STOP_ACTIVE')
    require_action_budget()
    if WORK.is_symlink():raise Hold('HOLD_WORK_SYMLINK')
    WORK.mkdir(mode=0o700,parents=False,exist_ok=True)
    if LOCK.is_symlink():raise Hold('HOLD_LOCK_SYMLINK')
    fd=os.open(LOCK,os.O_CREAT|os.O_RDWR|getattr(os,'O_NOFOLLOW',0),0o600)
    with os.fdopen(fd,'a+') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise Hold('HOLD_ALREADY_RUNNING')
        report={'schema':SCHEMA,'observed_at':utc(),'mode':'GUARDED_EXECUTION',
                'status':'RUNNING_PARTIAL_NOT_ACCEPTED','v23_drive_id':V23_DRIVE_FILE_ID,
                'v23_expected_sha256':V23_SHA,'source':source,
                'actions':[],'host_rebooted':False,'poller_restarted':False,
                'models_deleted':0,'weights_trained':False,'new_queue':False,
                'new_owner':False,'native_15_task_acceptance':False,
                'semantic_self_rewrite_production':False}
        deadline=time.monotonic()+MAX_APPLY_SECONDS
        atomic_report(REPORT,report)
        try:
            report['v23_transfer']=synchronize_v23()
            atomic_report(REPORT,report)
        except Hold as e:
            report['v23_transfer']={'state':str(e)}
            atomic_report(REPORT,report)
        if V23.exists() and sha(raw_regular(V23))==V23_SHA:
            ok=step('V23_INTEGRITY_VERIFY', [sys.executable,'-I','-B',str(V23),'--verify'],70,report,deadline)
            if not ok:report['passport_validation_hold']=True
        else:report['passport_validation_hold']=True
        # First use source-pinned incumbent AUTO15 v13.6; this does not issue fake TaskIDs.
        fleet=step('NATIVE_AUTO15_EXISTING_INSTALL', [sys.executable,'-I','-B',str(REPO/V136),'--install'],180,report,deadline)
        # Numeric C01-C08 bridges + 24/7 proposal observer (not native self-rewrite).
        bridges=step('C08_TYPED_BRIDGE_STAGE', [sys.executable,'-I','-B',str(REPO/V21),'once'],155,report,deadline)
        if bridges:
            step('C08_OBSERVER_SUPERVISOR_INSTALL',[sys.executable,'-I','-B',str(REPO/V21),'install'],105,report,deadline)
        # Existing v20 controls C05, metacognition and guardian. It is pre-ACK aware.
        if fleet:
            step('C05_METACOGNITION_247_INCUMBENT',[sys.executable,'-I','-B',str(REPO/V20),'apply'],335,report,deadline)
        else:
            report['actions'].append({'step':'C05_METACOGNITION_247_INCUMBENT',
                                      'status':'HOLD_FLEET_NOT_ATTESTED_NO_SECOND_INSTALL'})
        # Restart ONLY five previously authoritatively allowlisted core services,
        # and only if a fresh native owner snapshot proves no leases and idle chat.
        try:
            safe_owner_for_restart()
            if fleet:
                step('CORE_FIVE_NATIVE_GUARDED_RESTART', [sys.executable,'-I','-B',str(REPO/V133),'--apply'],230,report,deadline)
            else:report['actions'].append({'step':'CORE_FIVE_NATIVE_GUARDED_RESTART',
                                         'status':'HOLD_FLEET_NOT_ATTESTED'})
        except Hold as e:
            report['actions'].append({'step':'CORE_FIVE_NATIVE_GUARDED_RESTART',
                                      'status':str(e)})
        # K1 poller is the invoking transport. Host, poller, S03, COMBANK, GPU,
        # dispatch and model runtime never get blanket restarted inside its slot.
        report['full_stack_restart']={
            'status':'HOLD_NATIVE_POLL_CURSOR_QUIESCENCE_AND_EXTERNAL_RESTART_CONTROLLER_REQUIRED',
            'reason':'Old poller persists cursor before effect; task_admin cursor and native acceptance cannot be inferred. No reboot from invoking slot.',
            'protected_services':list(NO_RESTART)}
        report['post_audit']=status_probe()
        report['status']='GUARDED_ACTIONS_RECORDED_NOT_FULL_RESTART_NOT_PRODUCTION_ACCEPTED'
        report['completed_at']=utc()
        atomic_report(REPORT,report)
        print(json.dumps({'schema':SCHEMA,'status':report['status'],
            'native_15_pids':report['post_audit']['physical_15_verified'],
            'native_owner':report['post_audit'].get('owner'),
            'actions':report['actions'],'report':str(REPORT)},ensure_ascii=False))
        # Physically recorded actions can be real even with owner/COMBANK blocked.
        # Return 75 to distinguish incomplete full acceptance from success.
        return 75

def selftest():
    assert len(PINS)==7 and len(NO_RESTART)==7
    assert len(V23_SHA)==64 and V23_SIZE>4_000_000
    assert len(set(PINS.values()))==len(PINS)
    assert MAX_APPLY_SECONDS<900
    assert 'nox_control_poll' in NO_RESTART and 'nox_combank' in NO_RESTART
    assert len(STOP)==6
    return {'schema':SCHEMA,'selftest':'PASS_LOCAL_STATIC','native_k1':'NOT_TESTED',
            'full_restart':'NOT_TESTED','v23_sha256':V23_SHA}

def main(argv=None):
    ap=argparse.ArgumentParser(description='NOX V23 production handoff, guards rather than fake PASS')
    g=ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--selftest',action='store_true')
    g.add_argument('--audit',action='store_true')
    g.add_argument('--apply',action='store_true')
    g.add_argument('--full-restart',action='store_true')
    a=ap.parse_args(argv)
    if a.selftest:
        print(json.dumps(selftest(),sort_keys=True));return 0
    if a.audit:
        print(json.dumps(status_probe(),ensure_ascii=False,sort_keys=True));return 0
    if a.full_restart:
        # This command deliberately cannot race its own poller and invent owner grace.
        result={'schema':SCHEMA,'status':'HOLD_FULL_RESTART_NOT_AUTHORIZED_BY_RUNTIME',
                'protected_services':list(NO_RESTART),'required':[
                    'native owner CAS/STOP/lease/epoch',
                    'durable poller and task_admin intake cursor, ambiguous ACK reconciliation',
                    'no active attempts and no unknown effects',
                    'S03/COMBANK checkpoint and independently tested restore',
                    'external system restart controller and post-restart K1 readback']}
        print(json.dumps(result,ensure_ascii=False,sort_keys=True));return 75
    try:return apply()
    except (Hold,OSError,ValueError,TypeError) as e:
        info={'schema':SCHEMA,'status':'HOLD_FAIL_CLOSED',
              'reason':str(e) if isinstance(e,Hold) else type(e).__name__,
              'production_accepted':False,'full_restart':False}
        try:
            if REPORTS.is_dir() and not REPORTS.is_symlink():atomic_report(REPORT,info)
        except Exception:pass
        print(json.dumps(info,ensure_ascii=False,sort_keys=True));return 75

if __name__=='__main__':raise SystemExit(main())
