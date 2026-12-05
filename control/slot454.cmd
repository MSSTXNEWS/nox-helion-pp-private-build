set -eu
umask 077
r=/workspace/nox
test -d "$r/ops" && test ! -L "$r/ops" && test -d "$r/control_reports" && test ! -L "$r/control_reports" || exit 78
py=$(command -v python3)
case "$py" in /*) ;; *) exit 78;; esac
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
cat > "$t/w.py" <<'PY'
import argparse, datetime, fcntl, hashlib, json, os, shutil, subprocess, tempfile, time
from pathlib import Path
R=Path('/workspace/nox')
REP=R/'control_reports'
STATE=R/'state/pc_weight_vault'
TOOL=R/'ops/nox_storage_ops.py'
PIN='a027e7a8aa9f671f09cf73836585b88a6c84f532607c4680f69ecb11a0bef2f3'
FOLDER='1Vohj6L_efTPzyaMhkXjgQo5kvLGhdPqZ'
EXP=1797034800
def read(p):
    try:
        if p.resolve()==p and p.is_file() and p.stat().st_size<=1048576: return json.loads(p.read_bytes())
    except (OSError,ValueError):pass
    return None
def write(p,x):
    if p.parent.resolve()!=p.parent: raise ValueError('unsafe report destination')
    with tempfile.NamedTemporaryFile('w',dir=p.parent,delete=False) as t:
        temp=Path(t.name);json.dump(x,t,sort_keys=True);t.flush();os.fsync(t.fileno())
    try:os.replace(temp,p)
    finally:temp.unlink(missing_ok=True)
def stamp():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def snapshot():
    usage=shutil.disk_usage(R)
    cleanup=read(REP/'NOX-K1-cleanup-verified.json') or {}
    oss=read(REP/'slot190-result.txt') or {}
    receipt=read(REP/'NOX-PC-VAULT-RECEIPT.json') or {}
    calc=lambda x:x if type(x) is int else None
    d=dict(slot='slot454',checked_at=stamp(),filesystem_total_bytes=usage.total,filesystem_free_bytes=usage.free,
        cold_cleanup_status=cleanup.get('status','unverified'),
        cold_cleanup_measured_delta_bytes=calc(cleanup.get('freed_delta_bytes')),
        cold_cleanup_checked_at=cleanup.get('checked_at'),
        oss120b_status=oss.get('status','unverified'),
        oss120b_measured_delta_bytes=calc(oss.get('free_delta_bytes')),
        windows_receipt_present=receipt.get('kind')=='backup_verified')
    path=REP/'NOX-K1-disk-snapshot-454.json';write(path,d)
    print(json.dumps(d,sort_keys=True),flush=True)
    b=R/'bin/rclone';conf=R/'state/rclone/rclone.conf';access=read(REP/'slot437-storage-drive.txt') or {}
    if(access.get('status')=='roundtrip_verified' and b.is_file() and b.resolve()==b and conf.is_file() and conf.resolve()==conf and not conf.stat().st_mode&0o077):
        try:subprocess.run([str(b),'--config',str(conf),'copyto','--immutable',str(path),'gdrive:NOX-K1-disk-snapshot-454.json','--drive-root-folder-id',FOLDER,'--contimeout','5s','--timeout','10s','--retries','1','--low-level-retries','1'],check=False,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=18)
        except (OSError,subprocess.TimeoutExpired):pass
def run():
    if STATE.resolve()!=STATE or not STATE.is_dir():return
    with os.fdopen(os.open(STATE/'cleanup-auto.lock',os.O_CREAT|os.O_WRONLY|os.O_NOFOLLOW,0o600),'w') as f:
        try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return
        while time.time()<EXP:
            record=read(STATE/'cleanup-auto-run.json') or {}
            receipt=read(REP/'NOX-PC-VAULT-RECEIPT.json') or {}
            try:
                if receipt.get('kind')=='backup_verified' and receipt.get('sha256') and not record:
                    if TOOL.resolve()!=TOOL or not TOOL.is_file() or hashlib.sha256(TOOL.read_bytes()).hexdigest()!=PIN:return
                    before=dict(started_at=stamp(),receipt_time=receipt.get('checked_at'))
                    write(STATE/'cleanup-auto-run.json',before)
                    try:
                        p=subprocess.run(['nice','-n','10',__import__('sys').executable,'-I','-B',str(TOOL),'evict-verified-cold'],capture_output=True,timeout=1000,check=False,text=True)
                        result=json.loads(p.stdout)
                    except (OSError,ValueError,subprocess.TimeoutExpired):result=dict(status='hold_execution_unverified')
                    write(REP/'NOX-K1-cleanup-verified.json',result)
                    write(STATE/'cleanup-auto-run.json',dict(before,finished_at=stamp(),status=result.get('status')))
                    snapshot()
                    return
            except (OSError,ValueError):pass
            if record:return
            time.sleep(20)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['watch','snapshot']);a=p.parse_args()
    (run if a.mode=='watch' else snapshot)()
PY
"$py" -I -B "$t/w.py" snapshot
printf '%s\n' 'a027e7a8aa9f671f09cf73836585b88a6c84f532607c4680f69ecb11a0bef2f3  /workspace/nox/ops/nox_storage_ops.py' | sha256sum --strict -c --quiet
test -d "$r/state/pc_weight_vault" && test ! -L "$r/state/pc_weight_vault" || exit 78
dst=$r/ops/nox_pc_verified_cleanup.py
conf=/etc/supervisor/conf.d/nox_pc_verified_cleanup.conf
test -d /etc/supervisor/conf.d && test ! -L /etc/supervisor/conf.d || exit 78
cat > "$t/w.conf" <<CONF
[program:nox_pc_verified_cleanup]
command=$py -I -B /workspace/nox/ops/nox_pc_verified_cleanup.py watch
directory=/workspace/nox
autostart=true
autorestart=unexpected
exitcodes=0
startsecs=0
stdout_logfile=/workspace/nox/logs/pc_verified_cleanup.log
stdout_logfile_maxbytes=1MB
redirect_stderr=true
CONF
mkdir -p "$r/logs"
for pair in "$t/w.py:$dst" "$t/w.conf:$conf"; do
  src=${pair%%:*}; dest=${pair#*:}
  if [ -e "$dest" ] || [ -L "$dest" ]; then
    test -f "$dest" && test ! -L "$dest" && cmp -s "$src" "$dest" || exit 78
  else
    install -m 600 "$src" "$dest"
  fi
done
timeout 15s supervisorctl reread
timeout 20s supervisorctl update nox_pc_verified_cleanup
timeout 10s supervisorctl status nox_pc_verified_cleanup || true
