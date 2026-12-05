set -eu
umask 077
r=/workspace/nox/control_reports
test -d "$r" && test ! -L "$r" || exit 78
now=$(date -u +%s)
test "$now" -lt 1796434106 || exit 75
python3 -I -B - <<'PY'
import datetime, json, os, re, subprocess, tempfile
from pathlib import Path
R=Path('/workspace/nox/control_reports')
NAME=re.compile(r'[A-Za-z0-9_][A-Za-z0-9_.-]*(?::[A-Za-z0-9_][A-Za-z0-9_.-]*)?')
PROTECT=re.compile(r'bridge|pclink|pc_weight|pc_share|poll|control|report|receipt|sftp|ssh|relay|tunnel|sync|transfer|upload|download|vault|storage|health|watchdog|channel|router|cleanup|refetch|guard|backup')
WORK=re.compile(r'chat|model|llama|infer|train|worker|council|cascade|studio|selfwork|frontend|backend|queue|scheduler|agent|vllm|comfy|music|embed|creative|eval')
RUN={'RUNNING','STARTING','BACKOFF'}
def snapshot():
    p=subprocess.run(['supervisorctl','status'],capture_output=True,timeout=10,text=True)
    rows={}
    for line in p.stdout.splitlines():
        a=line.split()
        if len(a)>1 and NAME.fullmatch(a[0]) and a[1] in RUN|{'STOPPED','EXITED','FATAL','STOPPING','UNKNOWN'}:rows[a[0]]=a[1]
    if not rows:raise RuntimeError('supervisor_status_unavailable')
    return rows
def eligible(n):
    k=n.lower()
    return k.startswith(('nox_','nox-','nox:')) and not PROTECT.search(k) and bool(WORK.search(k))
def main():
    before=snapshot()
    tasks=[n for n,s in before.items() if s in RUN and eligible(n)]
    for n in tasks[:24]:
        try:subprocess.run(['supervisorctl','stop',n],capture_output=True,timeout=8)
        except subprocess.TimeoutExpired:pass
    after=snapshot()
    return dict(status='checked',stopped=[n for n in tasks if after.get(n)=='STOPPED'],not_confirmed=[n for n in tasks if after.get(n)!='STOPPED'],channels={n:s for n,s in after.items() if n.lower().startswith(('nox_','nox-','nox:')) and PROTECT.search(n.lower())},other_running=[n for n,s in after.items() if s in RUN and n.lower().startswith(('nox_','nox-','nox:')) and not PROTECT.search(n.lower()) and not eligible(n)])
try: out=main()
except (OSError,ValueError,RuntimeError,subprocess.TimeoutExpired):out=dict(status='hold_supervisor_unverified')
out['checked_at']=datetime.datetime.now(datetime.timezone.utc).isoformat()
with tempfile.NamedTemporaryFile('w',dir=R,delete=False) as t:
    temp=Path(t.name);json.dump(out,t,sort_keys=True);t.write('\n');t.flush();os.fsync(t.fileno())
try:os.replace(temp,R/'NOX-K1-workload-stop-483.json')
finally:temp.unlink(missing_ok=True)
print(json.dumps(out,sort_keys=True))
raise SystemExit(0 if out['status']=='checked' and not out['not_confirmed'] else 75)
PY
