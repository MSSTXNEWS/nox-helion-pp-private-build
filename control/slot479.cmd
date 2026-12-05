set -eu
umask 077
r=/workspace/nox
test -d "$r/control_reports" && test ! -L "$r/control_reports" || exit 78
now=$(date -u +%s)
test "$now" -lt 1796475529 || exit 75
nice -n 10 python3 -I -B - <<'PY'
import datetime, fcntl, hashlib, json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path
r=Path('/workspace/nox'); rep=r/'control_reports'; state=r/'state/pc_weight_vault'; helper=r/'ops/nox_storage_ops.py'
pin='a027e7a8aa9f671f09cf73836585b88a6c84f532607c4680f69ecb11a0bef2f3'
def run():
    if state.resolve()!=state or not state.is_dir():return dict(status='hold',reason='missing_vault')
    if helper.resolve()!=helper or not helper.is_file() or helper.stat().st_size>100000 or hashlib.sha256(helper.read_bytes()).hexdigest()!=pin:
        return dict(status='hold',reason='cleanup_helper_not_verified')
    fd=os.open(state/'cleanup-auto.lock',os.O_CREAT|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'w') as f:
        until=time.monotonic()+80
        while True:
            try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);break
            except BlockingIOError:
                if time.monotonic()>=until:return dict(status='hold',reason='shared_cleanup_lock_still_busy')
                time.sleep(4)
        rc=rep/'NOX-PC-VAULT-RECEIPT.json'
        if rc.resolve()!=rc or not rc.is_file() or rc.stat().st_size>1048576:return dict(status='hold',reason='no_pc_receipt')
        a=json.loads(rc.read_bytes())
        stamp=datetime.datetime.fromisoformat(a['checked_at'].replace('Z','+00:00'))
        age=(datetime.datetime.now(datetime.timezone.utc)-stamp).total_seconds()
        if a.get('kind')!='backup_verified' or not 0<=age<=86400:return dict(status='hold',reason='no_fresh_verified_pc_receipt')
        p=subprocess.run([sys.executable,'-I','-B',str(helper),'evict-verified-cold'],capture_output=True,timeout=440,text=True)
        return json.loads(p.stdout)
try:d=run()
except (OSError,ValueError,TypeError,KeyError,AttributeError,subprocess.TimeoutExpired) as e:d=dict(status='hold',reason=type(e).__name__)
d['checked_at']=datetime.datetime.now(datetime.timezone.utc).isoformat();d['free_bytes']=shutil.disk_usage(r).free
with tempfile.NamedTemporaryFile('w',dir=rep,delete=False) as t:
    temp=Path(t.name);json.dump(d,t,sort_keys=True);t.write('\n');t.flush();os.fsync(t.fileno())
try:os.replace(temp,rep/'NOX-K1-cold-cleanup-479.json')
finally:temp.unlink(missing_ok=True)
print(json.dumps(d,sort_keys=True))
raise SystemExit(75 if d['status'].startswith('hold') else 0)
PY
