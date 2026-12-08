#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""NOX HELION V25 - one-print guarded K1 execution of OneCanon V23.

This executable is a transport & integration driver, NOT a new owner or a
claim that a 15-PID fleet equals 15 independently accepted original TaskIDs.
It reuses the already committed owners/services, and never modifies S03,
COMBANK, task_admin, model weights, user content, STOP, or the host boot state.

The legacy NOX poller ACKs a slot before running its effects. This V25 script
therefore writes a durable per-stage intent BEFORE each child execution. An
unresolved intent blocks retries; the owner must reconcile the possible effect.
A separate sanitized readback is attempted through ALREADY approved personal
Drive OAuth. Publishing this file to GitHub is not native K1 proof.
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
import re
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import time
import uuid

SCHEMA = 'nox.onecanon.v25.native-guarded-oneprint'
ROOT = Path('/workspace/nox')
REPO = ROOT / 'control_repo'
STATE = ROOT / 'state'
REPORTS = ROOT / 'control_reports'
WORK = STATE / 'nox_v25_oneprint'
LOCK = WORK / 'oneprint.lock'
JOURNAL = WORK / 'stage_intents.json'
REPORT = REPORTS / 'NOX_V25_ONEPRINT_NATIVE.json'
PASSPORT = WORK / 'NOX_HELION_ONECANON_V23_PRINT.py'
PASSPORT_SHA = 'dcb3acbaba27f53bd175b5257855aecc146dc26f79cd255b39037247118014c3'
PASSPORT_SIZE = 4514882
PASSPORT_FILE = 'NOX_HELION_ONECANON_V23_PRINT.py'
PERSONAL_DRIVE_PROJECT_FOLDER = '1ewQ-R7z33fN0fKoMNNuFz1_3rCEP96v'
SELF = 'deploy/nox_v25_oneprint_k1.py'
FLEET = 'deploy/nox_auto15_native_megafleet_v12_8.py'
V136 = 'deploy/nox_v136_auto15_native_24x7.py'
V133 = 'deploy/nox_k1_megapatch_auto15_v13_3.py'
V20 = 'deploy/nox_v20_onecanon.py'
V21 = 'deploy/nox_v21_supercode_bridge.py'
DRIVE = 'deploy/nox_auto15_private_receipt_v12.py'
PINS = {
    FLEET: '313f798177fdb3c98781ccf0f1487635f52f4282',
    V136: '18511bb6d3b0f5837a9412da2782e043b9ea5a17',
    V133: 'cfb7ff4766248fb5c5818f9c069adac148e2f68c',
    V20: '571f887fefa081ec12ff32aacd6898dfdea9403a',
    V21: 'a0af7fc4c0893c17368569ca0a8c856835745600',
    DRIVE: '8cc9e2f9cbbb003d5912539717478b51df541dc2',
}
STOP = ('STOP','STOP_ALL','stop.active','stop_global','NOX_STOP','owner_stop.active')
PROTECTED = ('nox_control_poll','nox_dispatch_brain','nox_selfwork',
             'nox_s03_memory_service','nox_combank','nox_gpu_owner_v1',
             'nox_coder30b','nox_selfwork_auto15','nox_task_admin')
V20_SERVICES = ('nox_onecanon_metacognition_v20','nox_onecanon_c05_v20',
                'nox_onecanon_guardian_v20')
C08_SERVICE = 'nox_onecanon_c08_proposer_v21'
MIN_RAM_GIB, MIN_DISK_GIB = 1.5, 5.0
MAX_ACTION_SECONDS = 600
REMOTE_RECEIPT_SECONDS = 30
STAGE_RETRY = False  # Intent that might have executed must never be replayed blindly.

class Hold(RuntimeError):
    pass

def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')

def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()

def safe_regular(path: Path, limit: int = 5_000_000) -> bytes:
    if path.is_symlink() or not path.is_file():
        raise Hold('HOLD_UNTRUSTED_FILE:'+path.name)
    fd=os.open(str(path),os.O_RDONLY|getattr(os,'O_NOFOLLOW',0))
    with os.fdopen(fd,'rb') as f:
        st=os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_size>limit or st.st_size<0:
            raise Hold('HOLD_FILE_KIND_OR_SIZE:'+path.name)
        content=f.read(limit+1)
    if len(content)>limit:
        raise Hold('HOLD_FILE_OVERSIZE:'+path.name)
    return content

def read_json(path: Path, limit: int=131072):
    try:
        raw=safe_regular(path,limit)
        return json.loads(raw.decode('utf-8'))
    except (OSError,ValueError,TypeError,UnicodeError,Hold):
        return None

def atomic_json(path: Path, value):
    if path.is_symlink() or path.parent.is_symlink() or not path.parent.is_dir():
        raise Hold('HOLD_UNTRUSTED_REPORT_PATH:'+path.name)
    fd,temp=tempfile.mkstemp(prefix='.nox-v25-',dir=str(path.parent))
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f:
            json.dump(value,f,sort_keys=True,ensure_ascii=True,allow_nan=False,
                      separators=(',',':'))
            f.write('\n');f.flush();os.fsync(f.fileno())
        os.chmod(temp,0o600)
        os.replace(temp,path)
        dfd=os.open(str(path.parent),os.O_RDONLY)
        try:os.fsync(dfd)
        finally:os.close(dfd)
    finally:
        if os.path.lexists(temp):os.unlink(temp)

def run(cmd, limit=15, cwd=None, binary=False, env=None):
    try:
        return subprocess.run(cmd,check=False,stdin=subprocess.DEVNULL,
                              capture_output=True,text=not binary,timeout=limit,
                              cwd=str(cwd) if cwd else None,
                              env=env or dict(os.environ,GIT_TERMINAL_PROMPT='0'))
    except subprocess.TimeoutExpired:
        raise Hold('HOLD_TIMEOUT_POSSIBLE_EFFECT:'+str(cmd[0]))
    except OSError:
        raise Hold('HOLD_COMMAND_UNAVAILABLE:'+str(cmd[0]))

def git(*args):
    p=run(['git','-C',str(REPO),*args],20)
    if p.returncode:
        raise Hold('HOLD_GIT_EXEC:'+str(args[0]))
    return p.stdout.strip()

def source_gate():
    for path in (ROOT,REPO,REPO/'.git',STATE,REPORTS):
        if not path.is_dir() or path.is_symlink():
            raise Hold('HOLD_NOT_NATIVE_K1:'+path.name)
    if os.geteuid()!=0:
        raise Hold('HOLD_ROOT_REQUIRED')
    if git('symbolic-ref','--quiet','--short','HEAD')!='ops-activate':
        raise Hold('HOLD_CONTROL_BRANCH')
    pinned={}
    for rel,expected in PINS.items():
        path=REPO/rel
        if path.is_symlink() or not path.is_file() or \
           git('rev-parse','--verify','HEAD:'+rel)!=expected or \
           git('hash-object','--no-filters',str(path))!=expected:
            raise Hold('HOLD_SOURCE_SHA_DRIFT:'+rel)
        pinned[rel]=expected
    own=REPO/SELF
    if own.is_symlink() or not own.is_file():
        raise Hold('HOLD_SOURCE_UNCOMMITTED')
    blob=git('rev-parse','--verify','HEAD:'+SELF)
    if git('hash-object','--no-filters',str(own))!=blob:
        raise Hold('HOLD_SOURCE_WORKTREE_DRIFT')
    return {'branch':'ops-activate','self_git_blob':blob,'dependency_pins':pinned}

def stop_markers():
    return [p.name for base in (ROOT,STATE) for name in STOP
            if os.path.lexists(str(p:=base/name))]

def resources():
    s=os.statvfs(str(ROOT))
    disk=s.f_bavail*s.f_frsize/2**30
    avail=[]
    try:
        limit=Path('/sys/fs/cgroup/memory.max').read_text().strip()
        used=int(Path('/sys/fs/cgroup/memory.current').read_text().strip())
        if limit.isdigit():avail.append(max(0,(int(limit)-used)/2**30))
    except (OSError,ValueError):pass
    try:
        for row in Path('/proc/meminfo').read_text().splitlines():
            if row.startswith('MemAvailable:'):
                avail.append(int(row.split()[1])/2**20)
                break
    except (OSError,ValueError,IndexError):pass
    return {'ram_free_gib':round(min(avail),3) if avail else None,
            'disk_free_gib':round(disk,3),'free_inodes':s.f_favail}

def budget_gate(require_free=True):
    if stop_markers():raise Hold('HOLD_NATIVE_STOP_ACTIVE')
    r=resources()
    if require_free and (r['ram_free_gib'] is None or
                         r['ram_free_gib']<MIN_RAM_GIB or
                         r['disk_free_gib']<MIN_DISK_GIB or
                         r['free_inodes']<100):
        raise Hold('HOLD_NATIVE_RAM_DISK_OR_INODES')
    return r

def supervisor():
    p=run(['supervisorctl','status'],15)
    if p.returncode:raise Hold('HOLD_SUPERVISOR_UNAVAILABLE')
    states={}
    for line in p.stdout[:300_000].splitlines():
        parts=line.split()
        if len(parts)>=2:states[parts[0]]=parts[1]
    return states

def pinned_module(rel,name):
    if rel not in PINS:raise Hold('HOLD_UNPINNED_RUNTIME_MODULE')
    path=REPO/rel
    if path.is_symlink() or not path.is_file() or \
       git('rev-parse','--verify','HEAD:'+rel)!=PINS[rel] or \
       git('hash-object','--no-filters',str(path))!=PINS[rel]:
        raise Hold('HOLD_MODULE_PIN_MISMATCH')
    spec=importlib.util.spec_from_file_location(name,str(path))
    if spec is None or spec.loader is None:
        raise Hold('HOLD_MODULE_LOAD_SPEC')
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod

def native_owner():
    try:
        fleet=pinned_module(FLEET,'nox25_native_fleet')
        port=fleet.valid_owner()
        snapshot=port.read_attested_snapshot()
        if type(snapshot) is not dict or snapshot.get('schema')!='nox.owner-auto15.v12':
            raise Hold('HOLD_OWNER_SCHEMA')
        for key in ('native_attested','queue_is_incumbent','owner_cas_healthy',
                    'stop_healthy','s03_healthy','combank_healthy'):
            if snapshot.get(key) is not True:raise Hold('HOLD_OWNER_'+key)
        if snapshot.get('stop_active') is not False:
            raise Hold('HOLD_OWNER_STOP_ACTIVE_OR_UNKNOWN')
        age=snapshot.get('sample_age_s')
        if type(age) not in (int,float) or not 0<=age<=30:
            raise Hold('HOLD_OWNER_SNAPSHOT_STALE')
        if type(snapshot.get('active_leases')) is not list:
            raise Hold('HOLD_OWNER_LEASES_UNKNOWN')
        return snapshot
    except Hold:raise
    except Exception as exc:
        raise Hold('HOLD_NATIVE_OWNER_UNAVAILABLE:'+type(exc).__name__)

def restart_permission():
    s=native_owner()
    if s['active_leases']:raise Hold('HOLD_ACTIVE_NATIVE_LEASES')
    if s.get('chat_state')!='IDLE' or type(s.get('chat_idle_stable_pulses')) is not int \
       or s['chat_idle_stable_pulses']<3:
        raise Hold('HOLD_CHAT_NOT_IDLE')
    for key in ('owner_epoch','stop_epoch','queue_revision'):
        if type(s.get(key)) is not int or s[key]<=0:
            raise Hold('HOLD_OWNER_EPOCH_INVALID')
    return {'lease_count':0,'chat_idle_stable_pulses':s['chat_idle_stable_pulses'],
            'owner_epoch':s['owner_epoch'],'stop_epoch':s['stop_epoch'],
            'queue_revision':s['queue_revision']}

def prior_v24_unknown():
    # Never replay a V24 operation that might still be running or pending.
    oldpath=REPORTS/'NOX_V24_ONEPRINT_NATIVE.json'
    old=read_json(oldpath,262144)
    if os.path.lexists(str(oldpath)) and type(old) is not dict:
        return 'HOLD_PRIOR_V24_RECEIPT_UNREADABLE'
    if type(old) is dict and old.get('status')=='RUNNING_PARTIAL_NOT_ACCEPTED':
        return 'HOLD_PRIOR_V24_INTENT_UNRESOLVED'
    inboxpath=STATE/'control_inflight.json'
    inflight=read_json(inboxpath,1048576)
    if os.path.lexists(str(inboxpath)) and type(inflight) is not dict:
        return 'HOLD_LEGACY_POLLER_INFLIGHT_UNREADABLE'
    if type(inflight) is dict and any(str(k).startswith('slot97724.cmd:') and v
                                     for k,v in inflight.items()):
        return 'HOLD_PRIOR_V24_SLOT_INFLIGHT'
    # The V24 file lock is independent of its textual status.
    prior=STATE/'nox_v24_oneprint/oneprint.lock'
    if prior.is_symlink():return 'HOLD_PRIOR_V24_LOCK_SYMLINK'
    if prior.is_file():
        f=open(prior,'a+')
        try:
            try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:return 'HOLD_PRIOR_V24_EXECUTOR_RUNNING'
        finally:f.close()
    return None

def physical_probe():
    result={'observed_utc':utc(),'physical_15_pids':False,
            'accepted_original_taskids':'UNKNOWN',
            'independent_combank_readback':'UNKNOWN','s03_restart_replay':'UNKNOWN',
            'native_owner_bound':False}
    if not ROOT.is_dir():
        result['status']='NOT_K1_ENVIRONMENT';return result
    result['resources']=resources()
    result['native_stop']=bool(stop_markers())
    try:
        states=supervisor()
        result['fleet_supervisor_running']=sum(
            states.get('nox_auto15_exec_%02d'%j)=='RUNNING' for j in range(1,16))
        result['core_services_running']=sum(states.get(n)=='RUNNING' for n in V20_SERVICES)
        result['c08_running']=states.get(C08_SERVICE)=='RUNNING'
        result['poller_state']=states.get('nox_control_poll','UNKNOWN')
    except Hold as exc:result['supervisor_hold']=str(exc)
    try:
        mod=pinned_module(FLEET,'nox25_probe_fleet')
        sample=mod.monitor_sample()
        result['physical_15_pids']=(sample.get('physical_worker_pids_verified')==15
             and sample.get('physically_running_native_gated_workers')==15)
        result['heartbeat_owner_claim_count']=sample.get('local_owner_receipt_claim_count')
    except Exception as exc:result['fleet_hold']=type(exc).__name__
    try:
        owner=native_owner()
        result['native_owner_bound']=True
        result['native_active_leases']=len(owner['active_leases'])
        result['native_stop_epoch_attested']=owner.get('stop_epoch')
    except Hold as exc:result['owner_hold']=str(exc)
    if PASSPORT.is_file() and not PASSPORT.is_symlink():
        try:result['v23_verified']=sha(safe_regular(PASSPORT))==PASSPORT_SHA
        except Hold:result['v23_verified']=False
    result['status']='LIVE_OBSERVATION_WITH_NO_INDEPENDENT_ACCEPTANCE'
    return result

def remote_config():
    if not shutil.which('rclone'):
        return None,'HOLD_RCLONE_NOT_PRESENT'
    try:
        helper=pinned_module(DRIVE,'nox25_approved_personal_drive')
        remote,reason=helper.existing_personal_remote()
        return (remote,'APPROVED_EXISTING_PERSONAL_REMOTE') if remote else (None,'HOLD_'+reason)
    except Hold as exc:
        return None,str(exc)
    except Exception as exc:
        return None,'HOLD_DRIVE_HELPER_'+type(exc).__name__

def rclone_env(remote):
    return dict(os.environ,RCLONE_CONFIG=remote['conf'],GIT_TERMINAL_PROMPT='0')

def download_v23(remote):
    if PASSPORT.exists():
        b=safe_regular(PASSPORT)
        if len(b)!=PASSPORT_SIZE or sha(b)!=PASSPORT_SHA:
            raise Hold('HOLD_V23_EXISTING_BYTES_MISMATCH')
        return {'state':'ALREADY_SHA_VERIFIED','bytes':PASSPORT_SIZE}
    if remote is None:
        raise Hold('HOLD_V23_NO_APPROVED_REMOTE')
    tmp=WORK/('.v23-'+str(os.getpid())+'.tmp')
    if os.path.lexists(str(tmp)):
        raise Hold('HOLD_V23_TEMP_COLLISION')
    args=['rclone','copyto',remote['remote']+':'+PASSPORT_FILE,str(tmp),
          '--drive-root-folder-id='+PERSONAL_DRIVE_PROJECT_FOLDER,
          '--retries','1','--low-level-retries','1']
    try:
        p=run(args,65,binary=True,env=rclone_env(remote))
        if p.returncode!=0:raise Hold('HOLD_V23_REMOTE_READ_RC'+str(p.returncode))
        b=safe_regular(tmp)
        if len(b)!=PASSPORT_SIZE or sha(b)!=PASSPORT_SHA:
            raise Hold('HOLD_V23_SHA_OR_LENGTH')
        os.chmod(tmp,0o600)
        os.replace(tmp,PASSPORT)
        return {'state':'EXACT_SHA_VERIFIED','bytes':PASSPORT_SIZE,'sha256':PASSPORT_SHA}
    finally:
        if os.path.lexists(str(tmp)):os.unlink(tmp)

def sanitized(report,event):
    p=report.get('native_probe') or {}
    return {'schema':SCHEMA,'kind':'K1_SANITIZED_NATIVE_EVIDENCE',
            'event':event,'run_id':report['run_id'],'utc':utc(),
            'source_blob':report['source']['self_git_blob'],
            'passport_sha256':PASSPORT_SHA,
            'status':str(report.get('status','UNKNOWN'))[:100],
            'stage_states':[{'id':i['id'],'state':i['state']} for i in report.get('stages',[])][-10:],
            'physical_15_pids_observed':p.get('physical_15_pids') is True,
            'native_owner_bound':p.get('native_owner_bound') is True,
            'original_15_taskids_accepted':False,
            's03_restart_replay':'NOT_ATTESTED',
            'combank_independent_readback':'NOT_ATTESTED',
            'host_wide_restart':False,
            'no_private_queue_or_memory_data':True}

def deliver(report,event,remote):
    # Can prove K1 physically wrote a receipt ONLY if the previously approved
    # personal OAuth remote is available and the exact contents are read back.
    if remote is None:return {'state':'HOLD_NO_PREAPPROVED_PERSONAL_DRIVE'}
    body=(json.dumps(sanitized(report,event),ensure_ascii=True,sort_keys=True,
                     separators=(',',':'))+'\n').encode('utf-8')
    if len(body)>8192:raise Hold('HOLD_RECEIPT_TOO_LARGE')
    name='NOX_K1_V25_'+event+'_'+report['run_id']+'.json'
    target=remote['remote']+':'+name
    fd,tmp=tempfile.mkstemp(prefix='.nox25_receipt_',dir=str(REPORTS))
    try:
        with os.fdopen(fd,'wb') as f:
            f.write(body);f.flush();os.fsync(f.fileno())
        os.chmod(tmp,0o600)
        args=['rclone','copyto',tmp,target,'--drive-root-folder-id='+PERSONAL_DRIVE_PROJECT_FOLDER,
              '--no-traverse','--retries','1','--low-level-retries','1']
        p=run(args,REMOTE_RECEIPT_SECONDS,binary=True,env=rclone_env(remote))
        if p.returncode:return {'state':'HOLD_PERSONAL_DRIVE_COPY_RC_'+str(p.returncode)}
        cat=run(['rclone','cat',target,'--drive-root-folder-id='+PERSONAL_DRIVE_PROJECT_FOLDER],
                REMOTE_RECEIPT_SECONDS,binary=True,env=rclone_env(remote))
        if cat.returncode!=0 or cat.stdout!=body:
            return {'state':'HOLD_DRIVE_READBACK_MISMATCH'}
        return {'state':'REMOTE_READBACK_VERIFIED','sha256':sha(body),'file':name,
                'bytes':len(body)}
    except Hold as exc:
        return {'state':str(exc)}
    finally:
        if os.path.lexists(tmp):os.unlink(tmp)

def command_for(stage_id):
    m={
      'V23_INTEGRITY': [sys.executable,'-I','-B',str(PASSPORT),'--verify'],
      'AUTO15_EXISTING': [sys.executable,'-I','-B',str(REPO/V136),'--install'],
      'C08_TYPED_STAGE': [sys.executable,'-I','-B',str(REPO/V21),'once'],
      'C08_OBSERVER': [sys.executable,'-I','-B',str(REPO/V21),'install'],
      'C05_INCUMBENT': [sys.executable,'-I','-B',str(REPO/V20),'apply'],
      'CORE_FIVE_RESTART': [sys.executable,'-I','-B',str(REPO/V133),'--apply']}
    return m[stage_id]

STAGE_SPECS=(
    ('V23_INTEGRITY',45),
    ('AUTO15_EXISTING',140),
    ('C08_TYPED_STAGE',130),
    ('C08_OBSERVER',65),
    ('C05_INCUMBENT',215),
    ('CORE_FIVE_RESTART',155),
)

def stage_proven(stage_id):
    """Independent read-only evidence permitting NO-OP reuse of completed stage."""
    if stage_id=='V23_INTEGRITY':
        try:
            b=safe_regular(PASSPORT)
            return len(b)==PASSPORT_SIZE and sha(b)==PASSPORT_SHA
        except Hold:return False
    p=physical_probe()
    if stage_id=='AUTO15_EXISTING':return p.get('physical_15_pids') is True
    if stage_id=='C08_TYPED_STAGE':
        f=STATE/'nox_v21_evolution/bridges_4524_x10.bin'
        try:
            data=safe_regular(f,10000000)
            header_len=struct.calcsize('>8sHIH32s32s')
            record_len=struct.calcsize('>Q'+('QH'*10))
            if len(data)!=header_len+4524*record_len:
                return False
            magic,revision,count,links,*_=struct.unpack_from('>8sHIH32s32s',data)
            return magic==b'NOX21B10' and revision==21 and count==4524 and links==10
        except (Hold,OSError,ValueError,struct.error):return False
    if stage_id=='C08_OBSERVER':return p.get('c08_running') is True
    if stage_id=='C05_INCUMBENT':return p.get('core_services_running')==3
    if stage_id=='CORE_FIVE_RESTART':
        # Prior RUNNING is not proof of process restart. Do not replay.
        return False
    return False

def intent_value(stage_id):
    return {'id':stage_id,'state':'INTENT_UNKNOWN_EFFECT','utc':utc(),
            'command_digest':sha('\0'.join(command_for(stage_id)).encode('utf-8'))}

def perform_stage(stage_id, ceiling, report, deadline):
    # Durable stage journal prevents the pre-ACK poller from replaying a
    # mutating command when the process exits after producing an effect.
    journal=read_json(JOURNAL) or {'schema':SCHEMA,'records':{}}
    if journal.get('schema')!=SCHEMA or type(journal.get('records')) is not dict:
        raise Hold('HOLD_INTENT_JOURNAL_SCHEMA')
    prior=journal['records'].get(stage_id)
    if prior is not None:
        if prior.get('state')=='DONE_RC0' and stage_proven(stage_id):
            row={'id':stage_id,'state':'EXISTING_EFFECT_REATTESTED'}
            report['stages'].append(row);atomic_json(REPORT,report)
            return True
        # First failed or uncertain intent never gets retried automatically.
        row={'id':stage_id,'state':'HOLD_PRIOR_INTENT_RECONCILIATION_REQUIRED'}
        report['stages'].append(row);atomic_json(REPORT,report)
        return False
    available=deadline-time.monotonic()
    if available<40:
        report['stages'].append({'id':stage_id,'state':'HOLD_TIME_REMAINING'})
        atomic_json(REPORT,report);return False
    limit=int(min(ceiling,max(1,available-25)))
    budget_gate()
    if stage_id=='CORE_FIVE_RESTART':
        report['owner_restart_permission']=restart_permission()
        atomic_json(REPORT,report)
    journal['records'][stage_id]=intent_value(stage_id)
    atomic_json(JOURNAL,journal)
    report['stages'].append({'id':stage_id,'state':'INTENT_DURABLE'})
    atomic_json(REPORT,report)
    try:
        p=run(command_for(stage_id),limit,cwd=ROOT,binary=True)
        state='DONE_RC0' if p.returncode==0 else 'HOLD_NONZERO_POSSIBLE_EFFECT'
        row={'id':stage_id,'state':state,'rc':p.returncode,
             'stdout_sha256':sha(p.stdout),'stderr_sha256':sha(p.stderr),
             'completed_utc':utc()}
        journal['records'][stage_id]=row
        atomic_json(JOURNAL,journal)
        report['stages'].append({'id':stage_id,'state':state,'rc':p.returncode})
        atomic_json(REPORT,report)
        return p.returncode==0
    except Hold as exc:
        journal['records'][stage_id]={'id':stage_id,'state':'HOLD_UNCERTAIN_EFFECT',
                                      'reason':str(exc),'utc':utc()}
        atomic_json(JOURNAL,journal)
        report['stages'].append({'id':stage_id,'state':'HOLD_UNCERTAIN_EFFECT'})
        atomic_json(REPORT,report)
        return False

def finalise(report,remote):
    report['native_probe']=physical_probe()
    report['finished_utc']=utc()
    if report['status']=='RUNNING_NOT_ACCEPTED':
        report['status']='GUARDED_ATTEMPTS_COMPLETED_NOT_PRODUCTION_ACCEPTED'
    atomic_json(REPORT,report)
    report['final_delivery']=deliver(report,'FINAL',remote)
    atomic_json(REPORT,report)
    print(json.dumps({
        'schema':SCHEMA,'status':report['status'],
        'native_15_pids':report['native_probe']['physical_15_pids'],
        'owner_bound':report['native_probe']['native_owner_bound'],
        'start_delivery':report.get('start_delivery',{}).get('state'),
        'final_delivery':report['final_delivery']['state'],
        'stage_states':[{'id':x['id'],'state':x['state']} for x in report['stages']],
        'k1_receipt_path':str(REPORT),'full_stack_restarted':False,
        'accepted_15_taskids':False},ensure_ascii=True,sort_keys=True))
    return 75  # Not an accepted full production launch without native receipts.

def apply():
    source=source_gate()
    if WORK.is_symlink():raise Hold('HOLD_WORK_SYMLINK')
    WORK.mkdir(mode=0o700,parents=False,exist_ok=True)
    if LOCK.is_symlink():raise Hold('HOLD_LOCK_SYMLINK')
    fd=os.open(str(LOCK),os.O_RDWR|os.O_CREAT|getattr(os,'O_NOFOLLOW',0),0o600)
    with os.fdopen(fd,'a+') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise Hold('HOLD_PARALLEL_V25_EXECUTOR')
        old=prior_v24_unknown()
        report={'schema':SCHEMA,'run_id':uuid.uuid4().hex[:20],
                'started_utc':utc(),'status':'RUNNING_NOT_ACCEPTED',
                'source':source,'passport_sha256':PASSPORT_SHA,
                'stages':[],'deleted_weights':0,'changed_s03':False,
                'changed_combank':False,'created_second_owner':False,
                'host_rebooted':False,'poller_restarted':False,
                'original_15_taskids_accepted':False,
                'active_production_self_rewrite':False}
        atomic_json(REPORT,report)
        remote,reason=remote_config()
        report['drive_transport']=reason
        report['start_delivery']=deliver(report,'START',remote)
        atomic_json(REPORT,report)
        if old is not None:
            report['status']=old
            return finalise(report,remote)
        try:
            report['resource_preflight']=budget_gate()
        except Hold as exc:
            report['status']=str(exc)
            return finalise(report,remote)
        try:
            report['passport_transfer']=download_v23(remote)
            atomic_json(REPORT,report)
        except Hold as exc:
            report['passport_transfer']={'state':str(exc)}
            report['status']='HOLD_V23_MISSING_NO_RUNTIME_INSTALL'
            return finalise(report,remote)
        deadline=time.monotonic()+MAX_ACTION_SECONDS
        stages_completed={}
        for id,ceiling in STAGE_SPECS:
            if id=='C08_OBSERVER' and stages_completed.get('C08_TYPED_STAGE') is not True:
                report['stages'].append({'id':id,'state':'HOLD_C08_BRIDGE_REQUIRED'})
                continue
            if id=='C05_INCUMBENT' and stages_completed.get('AUTO15_EXISTING') is not True:
                report['stages'].append({'id':id,'state':'HOLD_AUTO15_REQUIRED'})
                continue
            if id=='CORE_FIVE_RESTART' and not all(stages_completed.get(s) is True for s in
                ('AUTO15_EXISTING','C08_OBSERVER','C05_INCUMBENT')):
                report['stages'].append({'id':id,'state':'HOLD_INCUMBENT_DEPENDENCIES'})
                continue
            try:
                stages_completed[id]=perform_stage(id,ceiling,report,deadline)
            except Hold as exc:
                report['stages'].append({'id':id,'state':str(exc)})
                stages_completed[id]=False
            if id=='V23_INTEGRITY' and not stages_completed[id]:
                report['status']='HOLD_V23_VALIDATION_NO_RUNTIME_INSTALL'
                break
            if stop_markers():
                report['status']='HOLD_NATIVE_STOP_AFTER_STEP'
                break
        report['full_restart']={
            'status':'HOLD_REQUIRES_NATIVE_CURSOR_QUIESCENCE_OWNER_STOP_S03_COMBANK_RESTORE',
            'no_host_reboot':True,'protected_services':list(PROTECTED),
            'reason':'The invoking poller ACKs before effects. Reboot or restart of poller, '
                     'task_admin, GPU owner, S03, COMBANK or host is not legal '
                     'without verified intake cursor, no unknown effects and '
                     'a separately proven backup/restore controller.'}
        return finalise(report,remote)

def selftest():
    assert len(PINS)==6 and len(STOP)==6 and len(set(PINS.values()))==6
    assert len(STAGE_SPECS)==6
    assert {'AUTO15_EXISTING','C05_INCUMBENT','C08_OBSERVER','CORE_FIVE_RESTART'} <= \
           {x for x,_ in STAGE_SPECS}
    assert 20<=MAX_ACTION_SECONDS<=700 and 0<REMOTE_RECEIPT_SECONDS<=55
    assert 'nox_control_poll' in PROTECTED and 'nox_combank' in PROTECTED
    assert len(PASSPORT_SHA)==64 and PASSPORT_SIZE==4514882
    for id,_ in STAGE_SPECS:
        c=command_for(id)
        assert c[0]==sys.executable and '-I' in c and '-B' in c
    assert sanitize_check()
    return {'schema':SCHEMA,'selftest':'PASS_LOCAL_SOURCE_ONLY',
            'native_host':'NOT_PROBED','production_15_taskids':'NOT_PROVED',
            'host_full_restart':'NOT_PROVED'}

def sanitize_check():
    fake={'run_id':'abcdef123456','source':{'self_git_blob':'f'*40},
          'stages':[{'id':'AUTO15_EXISTING','state':'HOLD'}]}
    v=sanitized(fake,'FINAL')
    return v['no_private_queue_or_memory_data'] and not any(k in v for k in
        ('task_id','credential','secret','s03_contents','combank_rows'))

def main(argv=None):
    parser=argparse.ArgumentParser(description='NOX V25 production driver, guarded one print')
    g=parser.add_mutually_exclusive_group(required=True)
    g.add_argument('--apply',action='store_true')
    g.add_argument('--audit',action='store_true')
    g.add_argument('--selftest',action='store_true')
    g.add_argument('--full-restart',action='store_true')
    a=parser.parse_args(argv)
    if a.selftest:
        print(json.dumps(selftest(),sort_keys=True));return 0
    if a.audit:
        print(json.dumps(physical_probe(),sort_keys=True));return 0
    if a.full_restart:
        print(json.dumps({'schema':SCHEMA,'status':'HOLD_FULL_RESTART_NOT_NATIVE_AUTHORIZED',
            'reasons':['POLL_PRE_ACK_CURSOR','TASK_ADMIN_INTAKE_UNRECONCILED',
                       'OWNER_LEASES_AND_STOP','S03_COMBANK_RESTORE_UNPROVEN',
                       'EXTERNAL_RESTART_CONTROLLER_REQUIRED'],
            'host_rebooted':False},sort_keys=True));return 75
    try:return apply()
    except (Hold,OSError,ValueError,TypeError) as exc:
        obj={'schema':SCHEMA,'status':'HOLD_FAIL_CLOSED',
             'reason':str(exc) if isinstance(exc,Hold) else type(exc).__name__,
             'original_15_taskids_accepted':False,'host_rebooted':False}
        if REPORTS.is_dir() and not REPORTS.is_symlink():
            try:atomic_json(REPORT,obj)
            except Exception:pass
        print(json.dumps(obj,sort_keys=True));return 75

if __name__=='__main__':
    raise SystemExit(main())
