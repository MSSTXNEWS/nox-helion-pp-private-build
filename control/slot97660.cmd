#!/usr/bin/env bash
# NOX K1 MEGAPRINT v13.4: a guarded one-shot continuation of existing slot97659.
# No second queue, no extra owner, no host reboot, no blind replay of effects.
set -Eeuo pipefail
umask 077
R=/workspace/nox/control_repo
STATE=/workspace/nox/state
REPORTS=/workspace/nox/control_reports
[[ -d "$R/.git" && -d "$STATE" && -d "$REPORTS" ]] || { echo HOLD_K1_NATIVE_ROOT; exit 75; }
pin() {
  [[ -f "$R/$1" && ! -L "$R/$1" ]] || { echo "HOLD_MISSING:$1"; exit 75; }
  [[ "$(git -C "$R" rev-parse --verify "HEAD:$1")" == "$2" ]] || { echo "HOLD_GIT_PIN:$1"; exit 75; }
  [[ "$(git -C "$R" hash-object --no-filters "$R/$1")" == "$2" ]] || { echo "HOLD_WORKTREE_PIN:$1"; exit 75; }
}
pin deploy/nox_megafinish_v13_4.py ff7dfc7768886f61ddfdf0f6f5fee3a5f5b8d0c0
pin deploy/nox_k1_megapatch_auto15_v13_3.py cfb7ff4766248fb5c5818f9c069adac148e2f68c
pin deploy/nox_auto15_native_megafleet_v12_8.py 313f798177fdb3c98781ccf0f1487635f52f4282
if [[ -e "$REPORTS/NOX_MEGAFINISH_V13_4.json" || -e "$REPORTS/NOX_AUTO15_MEGA_V13_3.json" ]]; then
  echo 'PREVIOUS_EFFECT_EXISTS_OR_UNKNOWN: no second apply; readback only'
else
  for n in STOP STOP_ALL stop.active stop_global NOX_STOP owner_stop.active; do
    [[ ! -e "$STATE/$n" && ! -L "$STATE/$n" ]] || { echo "HOLD_STOP:$n"; exit 75; }
  done
  timeout -k 2s 20s python3 -I -B "$R/deploy/nox_megafinish_v13_4.py" --selftest
  echo 'MEGAPRINT_NATIVE_ONE_SHOT_APPLY_ATTEMPT: NO_OS_REBOOT'
  timeout -k 8s 780s python3 -I -B "$R/deploy/nox_megafinish_v13_4.py" --apply
fi
python3 -I -B - <<'PY'
import datetime, hashlib, json, os, pathlib, subprocess, sys, tempfile, time, urllib.request
root=pathlib.Path('/workspace/nox'); reports=root/'control_reports'; state=root/'state'
core=('nox_autonomic_a_v12','nox_autonomic_b_v12','nox_autonomic_c_v12','nox_selfmodel_v1','nox_metacognition_v12')
result={'schema':'nox.native.megaprint.readback.v13.4','observed_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'HOLD','host_rebooted':False,'s03_changed':False,'native_combank_accepted':False,'supermind_v134_integrated':'NOT_ATTESTED'}
try:
    def read(name):
        p=reports/name
        if p.is_symlink() or not p.is_file() or p.stat().st_size>1000000:raise ValueError('HOLD_REPORT_FILE:'+name)
        return json.loads(p.read_bytes())
    m=read('NOX_MEGAFINISH_V13_4.json'); f=read('NOX_AUTO15_MEGA_V13_3.json')
    if m.get('schema')!='nox.native.megafinish.v13.4' or m.get('mode')!='APPLY' or m.get('status')!='CORE_5_RESTARTED_AUTO15_PIDS_15_COMBANK_UNVERIFIED':raise ValueError('HOLD_MEGAFINISH_NOT_ACCEPTED')
    if f.get('schema')!='nox.auto15.megapatch.v13.3' or f.get('status')!='15_NATIVE_GATED_WORKERS_AND_CORE_RESTARTED_NO_TASK_ACCEPTANCE_CLAIM' or f.get('system_restarted') is not True:raise ValueError('HOLD_NATIVE_FLEET_NOT_ACCEPTED')
    if f.get('worker_pids_verified')!=15 or set(f.get('core_restarted_services') or [])!=set(core):raise ValueError('HOLD_RESTART_TARGETS_OR_PIDS')
    if f.get('native_combank_accepted') is not False or m.get('native_combank_accepted') is not False:raise ValueError('HOLD_COMBANK_CLAIM_UNTRUSTED')
    proc=subprocess.run(['supervisorctl','status'],capture_output=True,text=True,timeout=12,check=False)
    if proc.returncode:raise ValueError('HOLD_SUPERVISOR')
    statuses={r.split()[0]:r.split()[1] for r in proc.stdout.splitlines() if len(r.split())>=2}
    if any(statuses.get(n)!='RUNNING' for n in core):raise ValueError('HOLD_CORE_NOT_RUNNING')
    fleet=state/'nox_auto15_native_v12_8'
    pids=[];inflight=0
    for n in range(1,16):
        role=f'{n:02d}';srv='nox_auto15_exec_'+role
        if statuses.get(srv)!='RUNNING':raise ValueError('HOLD_WORKER_SUPERVISOR:'+role)
        path=fleet/('worker_'+role+'.json')
        if path.is_symlink() or not path.is_file() or path.stat().st_size>65536:raise ValueError('HOLD_WORKER_REPORT:'+role)
        v=json.loads(path.read_bytes()); age=time.time()-path.stat().st_mtime
        pid=v.get('pid')
        if v.get('schema')!='nox.auto15.native-fleet.v12.8' or v.get('role')!=role or not isinstance(pid,int) or pid<2 or not -5<=age<=70:raise ValueError('HOLD_WORKER_HEARTBEAT:'+role)
        cmdline=(pathlib.Path('/proc')/str(pid)/'cmdline').read_bytes().split(b'\0')
        cmds=[x.decode('utf-8','replace') for x in cmdline if x]
        if '/opt/nox-auto15-native-v12-8/megafleet.py' not in cmds or '--worker' not in cmds or role not in cmds or pid in pids:raise ValueError('HOLD_WORKER_PID_IDENTITY:'+role)
        pids.append(pid)
        if v.get('state')=='NATIVE_STARTED_WAIT_READBACK' and v.get('native_task_id'):inflight+=1
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*a,**kw):return None
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    def get(port,path,body=None):
        data=json.dumps(body).encode() if body is not None else None
        req=urllib.request.Request('http://127.0.0.1:'+str(port)+path, data=data,method='POST' if data is not None else 'GET',headers={'Content-Type':'application/json'} if data else {})
        with opener.open(req,timeout=18) as response:
            if response.status!=200:raise ValueError('HOLD_HTTP_STATUS')
            b=response.read(260001)
            if len(b)>260000:raise ValueError('HOLD_HTTP_OVERSIZE')
            return json.loads(b)
    inferred=False
    for port in (8813,8104):
        try:
            ids=[x.get('id') for x in get(port,'/v1/models').get('data',[]) if isinstance(x,dict) and isinstance(x.get('id'),str)]
            if not ids:continue
            response=get(port,'/v1/chat/completions?autoload=false',{'model':ids[0],'messages':[{'role':'user','content':'Reply READY'}],'max_tokens':24,'temperature':0.0,'stream':False})
            c=response.get('choices') or []; msg=c[0].get('message') if c else {}
            inferred=bool((msg or {}).get('content') or (msg or {}).get('reasoning_content'))
            if inferred:break
        except (OSError,ValueError,TypeError,KeyError,IndexError):continue
    if not inferred:raise ValueError('HOLD_NO_LIVE_CHAT_INFERENCE')
    result.update(status='CORE_LIVE_15_WORKERS_CHAT_INFERRED_NOT_FULL_AUTONOMY',core_running=5,worker_pids_verified=15,active_native_worker_tasks_from_heartbeat=inflight,chat_inference=True,receipt_age_seconds=round(time.time()-(reports/'NOX_MEGAFINISH_V13_4.json').stat().st_mtime,1))
except (OSError,ValueError,TypeError,KeyError,IndexError,subprocess.TimeoutExpired) as e:
    result['reason']=str(e) if isinstance(e,ValueError) else type(e).__name__
out=reports/'NOX_V134_MEGAPRINT_READBACK.json'
if out.is_symlink() or not reports.is_dir() or reports.is_symlink():sys.exit(75)
fd,tmp=tempfile.mkstemp(prefix='.nox-v134-',dir=str(reports))
try:
    with os.fdopen(fd,'w') as stream:
        json.dump(result,stream,ensure_ascii=False,sort_keys=True);stream.write('\n');stream.flush();os.fsync(stream.fileno())
    os.chmod(tmp,0o600);os.replace(tmp,out)
finally:
    if os.path.exists(tmp):os.unlink(tmp)
print(json.dumps(result,ensure_ascii=False,sort_keys=True))
sys.exit(0 if result['status'].startswith('CORE_LIVE_15_') else 75)
PY
