set -eu
umask 077
r=/workspace/nox/control_reports
test -d "$r" && test ! -L "$r" || exit 78
python3 -I -B - <<'PY'
import datetime as dt, json, os, re, shutil, subprocess as sp, tempfile, time, urllib.request
from pathlib import Path
D=Path('/workspace/nox/control_reports')
def run(*a,timeout=5):
    try:return sp.run(a,capture_output=True,text=True,timeout=timeout)
    except (OSError,sp.TimeoutExpired):return None
def status(n):
    q=run('supervisorctl','status',n)
    m=re.match(re.escape(n)+r'\s+(RUNNING|STARTING|STOPPED|BACKOFF|FATAL|EXITED|UNKNOWN)\b',q.stdout) if q else None
    return m[1] if m else 'UNAVAILABLE'
def health():
    start=time.monotonic()
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open('http://127.0.0.1:8790/health',timeout=3) as z:j=json.loads(z.read(65536))
        ok=isinstance(j,dict) and j.get('ok') is True and isinstance(j.get('brain'),dict) and type(j.get('ts')) in (int,float) and abs(time.time()-j['ts'])<45
        return dict(ok=ok,health_probe_ms=round((time.monotonic()-start)*1000,1))
    except (ValueError,OSError):return dict(ok=False)
s=status('nox_cascade')
q=run('supervisorctl','tail','nox_cascade','stderr')
log=q.stdout[-8192:].lower() if q and q.returncode==0 else ''
patterns=(('port_conflict','address already in use'),('missing_import','modulenotfounderror'),('missing_file','filenotfounderror'),('cuda_oom','cuda out of memory'),('out_of_memory','out of memory'),('permission','permission denied'))
why=next((k for k,t in patterns if t in log),'not_classified')
sock=run('ss','-H','-ltn','sport = :8790')
busy=bool(sock.stdout.strip()) if sock and sock.returncode==0 else None
before=health();retry=False
if s in ('BACKOFF','FATAL','EXITED') and why=='port_conflict' and busy is False and not before['ok']:
    # One retry only when the original conflict has cleared. No kill or restart.
    retry=True
    run('supervisorctl','start','nox_cascade',timeout=12)
    time.sleep(2)
gpu=run('nvidia-smi','--query-gpu=memory.used,memory.free,utilization.gpu,temperature.gpu','--format=csv,noheader,nounits')
rows=[]
if gpu and gpu.returncode==0:
    for l in gpu.stdout.splitlines()[:8]:
        v=[x.strip() for x in l.split(',')]
        if len(v)==4 and all(x.isdecimal() for x in v):rows.append(list(map(int,v)))
d=dict(checked_at=dt.datetime.now(dt.timezone.utc).isoformat(),cascade_before=s,cascade_after=status('nox_cascade'),reason_class=why,
       was_listening_8790=busy,one_start_attempt=retry,health=health(),gpu_memory_used_free_util_temperature=rows,
       disk_free_bytes=shutil.disk_usage('/workspace/nox').free,inference_benchmark='NOT_RUN',config_changed=False)
with tempfile.NamedTemporaryFile('w',dir=D,delete=False) as t:
    temp=Path(t.name);json.dump(d,t,sort_keys=True);t.write('\n');t.flush();os.fsync(t.fileno())
try:os.replace(temp,D/'NOX-K1-cascade-preflight-488.json')
finally:temp.unlink(missing_ok=True)
print(json.dumps(d,sort_keys=True))
PY
