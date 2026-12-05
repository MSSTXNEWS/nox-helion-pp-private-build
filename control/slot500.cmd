#!/bin/bash
set -eu
umask 077
case "$(hostname | tr '[:upper:]' '[:lower:]')" in c.62038702) ;; *) exit 64;; esac
limit=1796439562
test "$(date -u +%s)" -lt "$limit" || exit 75
root=/workspace/nox/control_reports
test -d "$root" && test ! -L "$root" || exit 78
py=$(command -v python3)
tmp=$(mktemp /tmp/nox-workload-stop-500.XXXXXXXX)
trap 'rm -f -- "$tmp"' EXIT
cat > "$tmp" <<'PY'
import concurrent.futures as cf, datetime as dt, fcntl, json, os, re, subprocess as sp, tempfile, time
from pathlib import Path
P=Path('/workspace/nox/control_reports')
SERVICE=re.compile(r'^nox[_-][A-Za-z0-9_.-]+(?::[A-Za-z0-9_.-]+)?$')
ACTIVE={'RUNNING','STARTING','BACKOFF','STOPPING','EXITED'}
PROTECT=re.compile(r'bridge|(^|[_-])channels?($|[_-])|control|report|receipt|sftp|(^|[_-])ssh($|[_-])|relay|tunnel|pclink|pc_link|pc_weight|pc_share|sync|transfer|upload|(^|[_-])vault($|[_-])|status_site|health|proxy|gateway|transport|remote_access|web_chat_url',re.I)
RELAUNCH=re.compile(r'guard|watchdog|scheduler|curator|manager|self_impl|orchestr',re.I)
def call(*args,timeout):
    try:return sp.run(['supervisorctl',*args],capture_output=True,text=True,timeout=timeout)
    except (OSError,sp.TimeoutExpired):return None
def inventory():
    p=call('status',timeout=7)
    if p is None:raise RuntimeError('supervisor_unavailable')
    rows={}
    for l in p.stdout.splitlines():
        z=l.split()
        if len(z)>=2 and SERVICE.fullmatch(z[0]) and z[1] in ACTIVE|{'STOPPED','FATAL','UNKNOWN','DISABLED'}:rows[z[0]]=z[1]
    if not any(n.split(':')[-1]=='nox_control_poll' for n in rows):raise RuntimeError('control_poller_not_in_supervisor_inventory')
    return rows
def stopper(n):
    p=call('stop',n,timeout=22)
    return 'timeout_or_unavailable' if p is None else ('stop_accepted' if p.returncode==0 else 'stop_not_confirmed')
def passes(rows):
    tasks=[n for n,s in rows.items() if not PROTECT.search(n) and s in ACTIVE and s!='STOPPING']
    result={}
    with cf.ThreadPoolExecutor(max_workers=4) as pool:
        for phase in ([n for n in tasks if RELAUNCH.search(n)],[n for n in tasks if not RELAUNCH.search(n)]):
            result.update(zip(phase,pool.map(stopper,phase)))
    return result
def main():
    before=inventory()
    results=passes(before)
    time.sleep(2)
    mid=inventory()
    results.update(passes(mid))
    time.sleep(2)
    after=inventory()
    remaining={n:s for n,s in after.items() if not PROTECT.search(n) and s in ACTIVE|{'UNKNOWN'}}
    remaining.update({n:'UNSEEN' for n,s in before.items() if not PROTECT.search(n) and s in ACTIVE and n not in after})
    protected={n:{'before':s,'after':after.get(n,'UNSEEN')} for n,s in before.items() if PROTECT.search(n)}
    lost=[n for n,s in protected.items() if s['before']=='RUNNING' and s['after']!='RUNNING']
    return dict(status='partial' if remaining or lost else 'stopped',
                stopped=sorted(n for n,v in before.items() if v in ACTIVE and not PROTECT.search(n) and after.get(n)=='STOPPED'),
                remaining=remaining,protected=protected,protected_not_running=lost,
                actions=results,scope='nox_supervised_workloads_only')
with os.fdopen(os.open(P/'.nox-workload-stop-500.lock',os.O_CREAT|os.O_WRONLY|os.O_NOFOLLOW,0o600),'w') as lock:
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:raise SystemExit(75)
    try:out=main()
    except RuntimeError as e:out=dict(status='hold',reason=str(e))
    out['checked_at']=dt.datetime.now(dt.timezone.utc).isoformat()
    with tempfile.NamedTemporaryFile(mode='w',dir=P,prefix='.workload-stop-500.',delete=False) as t:
        json.dump(out,t,sort_keys=True)
        t.write('\n')
        p=t.name
    os.replace(p,P/'NOX-K1-workload-stop-500.json')
    print(json.dumps(out,sort_keys=True))
PY
"$py" -I -B -c 'import sys; compile(open(sys.argv[1],"rb").read(),sys.argv[1],"exec")' "$tmp"
nohup sh -c 'timeout -k 6s 600s "$1" -I -B "$2"; z=$?; rm -f -- "$2"; exit "$z"' sh "$py" "$tmp" </dev/null >/dev/null 2>&1 &
trap - EXIT
printf 'NOX_STOP_WORKER_DISPATCHED pid=%s report=NOX-K1-workload-stop-500.json\n' "$!"
