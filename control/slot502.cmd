#!/bin/bash
set -eu
umask 077
case "$(hostname | tr '[:upper:]' '[:lower:]')" in c.62038702) ;; *) exit 64;; esac
limit=1796439911
test "$(date -u +%s)" -lt "$limit" || exit 75
r=/workspace/nox/control_reports
test -d "$r" && test ! -L "$r" || exit 78
py=$(command -v python3)
t=$(mktemp /tmp/nox-swapoff-502.XXXXXXXX)
trap 'rm -f -- "$t"' EXIT
cat > "$t" <<'PY'
import datetime as dt, json, os, re, subprocess as sp, tempfile, time
from pathlib import Path
P=Path('/workspace/nox/control_reports')
STOP=P/'NOX-K1-workload-stop-500.json'
KEEP=re.compile(r'bridge|(^|[_-])channels?($|[_-])|control|report|receipt|sftp|(^|[_-])ssh($|[_-])|relay|tunnel|pclink|pc_link|pc_weight|pc_share|sync|transfer|upload|(^|[_-])vault($|[_-])|status_site|health|proxy|gateway|transport|remote_access|web_chat_url',re.I)
ACTIVE={'RUNNING','STARTING','STOPPING','BACKOFF','UNKNOWN'}
MIN_KIB=16*1024*1024
def stats():
    vals={}
    for line in Path('/proc/meminfo').read_text().splitlines():
        bits=line.split()
        if bits and bits[0] in ('MemAvailable:','SwapFree:','SwapTotal:'):
            vals[bits[0][:-1]]=int(bits[1])
    return vals
def devices():
    rows=[]
    for line in Path('/proc/swaps').read_text().splitlines()[1:]:
        c=line.split()
        if len(c)!=5 or not re.fullmatch(r'/[A-Za-z0-9_./-]+',c[0]) or '..' in Path(c[0]).parts:
            raise RuntimeError('swap_paths_unverified')
        rows.append((c[0],int(c[3])))
    return rows
def stopped_receipt():
    try:
        if STOP.resolve()!=STOP or not STOP.is_file() or STOP.stat().st_size>1048576:return False
        x=json.loads(STOP.read_bytes())
        stamp=dt.datetime.fromisoformat(x['checked_at'])
        age=(dt.datetime.now(dt.timezone.utc)-stamp).total_seconds()
        return x.get('status')=='stopped' and x.get('scope')=='nox_supervised_workloads_only' and 0<=age<1200
    except (OSError,ValueError,TypeError,KeyError,AttributeError):return False
def active():
    p=sp.run(['supervisorctl','status'],capture_output=True,text=True,timeout=8)
    rows=[l.split() for l in p.stdout.splitlines()]
    names={x[0]:x[1] for x in rows if len(x)>=2 and x[0].startswith(('nox_','nox-'))}
    if names.get('nox_control_poll')!='RUNNING':raise RuntimeError('control_poller_not_confirmed')
    return sum(s in ACTIVE and not KEEP.search(n) for n,s in names.items())
def safe():
    m=stats(); d=devices()
    if not d and m['SwapTotal']==0:return m,d
    if m['SwapTotal']!=m['SwapFree'] or any(n for _,n in d):raise RuntimeError('swap_in_use')
    if m['MemAvailable']<MIN_KIB:raise RuntimeError('ram_headroom_below_16_gib')
    if active():raise RuntimeError('workloads_still_active')
    return m,d
def main():
    m=stats(); d=devices()
    if not d and m['SwapTotal']==0:return 'already_off'
    for _ in range(25):
        if stopped_receipt():break
        time.sleep(12)
    else:raise RuntimeError('workload_stop_not_confirmed')
    m,d=safe()
    for path,_ in d:
        _,now=safe()
        if path not in {p for p,_ in now}:continue
        p=sp.run(['swapoff','--',path],stdout=sp.DEVNULL,stderr=sp.DEVNULL,timeout=28)
        if p.returncode!=0:raise RuntimeError('swapoff_not_permitted_or_failed')
    if devices() or stats()['SwapTotal']!=0:raise RuntimeError('swap_still_enabled')
    return 'off'
try:out={'status':main()}
except (OSError,ValueError,TypeError,KeyError,sp.TimeoutExpired):out={'status':'hold','reason':'preflight_or_operation_failed'}
except RuntimeError as e:out={'status':'hold','reason':str(e)}
out['checked_at']=dt.datetime.now(dt.timezone.utc).isoformat()
try:out['swap_kib']=stats()['SwapTotal'];out['mem_available_kib']=stats()['MemAvailable']
except (OSError,ValueError,KeyError):pass
with tempfile.NamedTemporaryFile(mode='w',dir=P,prefix='.swap-502.',delete=False) as t:
    json.dump(out,t,sort_keys=True);t.write('\n')
os.replace(t.name,P/'NOX-K1-swap-502.json')
PY
"$py" -I -B -c 'import sys; compile(open(sys.argv[1],"rb").read(),sys.argv[1],"exec")' "$t"
nohup sh -c 'timeout -k 6s 450s "$1" -I -B "$2"; z=$?; rm -f -- "$2"; exit "$z"' sh "$py" "$t" </dev/null >/dev/null 2>&1 &
trap - EXIT
printf 'NOX_SWAP_CHECK_DISPATCHED pid=%s report=NOX-K1-swap-502.json\n' "$!"
