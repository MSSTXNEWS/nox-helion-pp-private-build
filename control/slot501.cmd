#!/bin/bash
set -eu
umask 077
case "$(hostname | tr '[:upper:]' '[:lower:]')" in c.62038702) ;; *) exit 64;; esac
test "$(date -u +%s)" -lt 1796439733 || exit 75
test -d /workspace/nox/control_reports && test ! -L /workspace/nox/control_reports || exit 78
python3 -I -B - <<'PY'
import datetime as dt, hashlib, json, os, re, runpy, subprocess, tempfile
from pathlib import Path
p=Path('/workspace/nox/control_reports')
q=subprocess.run(['supervisorctl','status'],capture_output=True,text=True,timeout=8)
labels={'RUNNING','STARTING','STOPPING','BACKOFF','STOPPED','EXITED','FATAL','UNKNOWN','DISABLED'}
keep=re.compile(r'bridge|(^|[_-])channels?($|[_-])|control|report|receipt|sftp|(^|[_-])ssh($|[_-])|relay|tunnel|pclink|pc_link|pc_weight|pc_share|sync|transfer|upload|(^|[_-])vault($|[_-])|status_site|health|proxy|gateway|transport|remote_access|web_chat_url',re.I)
row=re.compile(r'^nox[_-][A-Za-z0-9_.-]+(?::[A-Za-z0-9_.-]+)?$')
states={x[0]:x[1] for l in q.stdout.splitlines() if len(x:=l.split())>=2 and row.fullmatch(x[0]) and x[1] in labels}
channels={k:v for k,v in states.items() if keep.search(k)}
jobs={k:v for k,v in states.items() if not keep.search(k)}
running={k:v for k,v in jobs.items() if v in {'RUNNING','STARTING','STOPPING','BACKOFF','UNKNOWN'}}
before_status='missing'
r=p/'NOX-K1-workload-stop-500.json'
if r.is_file() and not r.is_symlink() and r.stat().st_size<=1048576:
    try:
        v=json.loads(r.read_bytes())
        if v.get('status') in ('stopped','partial','hold'):before_status=v['status']
    except (OSError,ValueError,TypeError,AttributeError):pass
poll=channels.get('nox_control_poll')
known=poll in labels and bool(jobs)
summary=dict(schema='nox.public.workload.v1',generated_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
    slot500_receipt=before_status,all_observed_workloads_inactive=(not running) if known else None,
    workloads_observed=len(jobs),active_or_unknown=len(running),poller_running=(poll=='RUNNING') if poll else None,
    running_channels=sum(x=='RUNNING' for x in channels.values()))
with tempfile.NamedTemporaryFile(mode='w',dir=p,prefix='.workload-status-501.',delete=False) as t:
    json.dump(dict(summary=summary,workloads=jobs,channels=channels),t,sort_keys=True)
    t.write('\n')
os.replace(t.name,p/'NOX-K1-workload-status-501.json')
print(json.dumps(summary,sort_keys=True),flush=True)
worker=Path('/workspace/nox/state/github-live-30s-public-v2/worker.py')
if worker.is_file() and not worker.is_symlink() and worker.stat().st_size<=65536:
    if hashlib.sha256(worker.read_bytes()).hexdigest()=='c670cd76c5a5cc770723b102cfcdc32c5634ac9dd9902c4c3f838d22b07c79eb':
        loader=runpy.run_path(str(worker))
        f=loader['deliver']
        f.__globals__.update(REF='refs/heads/nox-workload-status-public',MARK=summary['schema'])
        try:print('NOX_WORKLOAD_PUBLISHED '+f(summary),flush=True)
        except (RuntimeError,OSError,ValueError,subprocess.TimeoutExpired):print('NOX_WORKLOAD_PUBLISH_NOT_CONFIRMED',flush=True)
PY
