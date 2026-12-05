set -eu
umask 077
r=/workspace/nox
test -d "$r/ops" && test ! -L "$r/ops" && test -d /etc/supervisor/conf.d && test ! -L /etc/supervisor/conf.d || exit 78
py=$(command -v python3)
case "$py" in /*) ;; *) exit 78;; esac
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
cat > "$t/poll.py" <<'PY'
import datetime, json, os, re, shutil, tempfile, time
from pathlib import Path
root=Path('/workspace/nox'); reports=root/'control_reports'
def read(name):
    p=reports/name
    try:
        if p.resolve()==p and p.is_file() and p.stat().st_size<=1048576:
            j=json.loads(p.read_bytes())
            if isinstance(j,dict):return j
    except (OSError,ValueError):pass
    return {}
def header(slot):
    p=reports/('slot'+str(slot)+'.txt')
    try:
        if p.resolve()!=p or not p.is_file():return None
        with p.open('rb') as f: line=f.readline(320).decode(errors='replace')
        g=re.search(r'^# slot\d+\.cmd\s+([0-9-]+ [0-9:]+)\s+rc=([A-Za-z0-9_-]+)',line)
        return {'time_utc':g[1],'rc':g[2]} if g else None
    except OSError:return None
def num(d,k):
    x=d.get(k)
    return x if type(x) is int else None
def once():
    if reports.resolve()!=reports or not reports.is_dir():raise ValueError('unsafe report destination')
    cwd=shutil.disk_usage(root)
    c=read('NOX-K1-cleanup-verified.json')
    o=read('slot190-result.txt')
    win=read('NOX-PC-VAULT-RECEIPT.json')
    d=dict(source='NOX-K1',checked_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
      disk_free_bytes=cwd.free,disk_total_bytes=cwd.total,
      cold_cleanup_measured_delta_bytes=num(c,'freed_delta_bytes'),
      cold_cleanup_completed_at=c.get('checked_at'),
      cold_deleted_file_count=sum(1 for x in c.get('data',[]) if isinstance(x,dict) and x.get('status')=='deleted') if isinstance(c.get('data'),list) else None,
      oss120b_status=o.get('status','unverified'),
      oss120b_measured_delta_bytes=num(o,'free_delta_bytes'),
      pc_backup_verified=win.get('kind')=='backup_verified',
      slots={str(k):header(k) for k in (190,433,434,440,448,453,454)})
    with tempfile.NamedTemporaryFile('w',dir=reports,delete=False) as t:
        temp=Path(t.name);json.dump(d,t,sort_keys=True);t.write('\n');t.flush();os.fsync(t.fileno())
    try:os.replace(temp,reports/'NOX-K1-LIVE-30S.txt')
    finally:temp.unlink(missing_ok=True)
    return d
if __name__=='__main__':
    import sys
    if '--once' in sys.argv: print(json.dumps(once(),sort_keys=True))
    else:
        while True:
            try:once()
            except (OSError,ValueError):pass
            time.sleep(30)
PY
"$py" -I -B "$t/poll.py" --once
cat > "$t/poll.conf" <<CONF
[program:nox_sftp_report_30s]
command=$py -I -B /workspace/nox/ops/nox_sftp_report_30s.py
directory=/workspace/nox
autostart=true
autorestart=true
startsecs=1
stdout_logfile=/dev/null
stdout_logfile_maxbytes=0
stderr_logfile=/dev/null
stderr_logfile_maxbytes=0
CONF
for pair in "$t/poll.py:$r/ops/nox_sftp_report_30s.py" "$t/poll.conf:/etc/supervisor/conf.d/nox_sftp_report_30s.conf"; do
  src=${pair%%:*}; dst=${pair#*:}
  if [ -e "$dst" ] || [ -L "$dst" ]; then
    test -f "$dst" && test ! -L "$dst" && cmp -s "$src" "$dst" || exit 78
  else
    install -m 600 "$src" "$dst"
  fi
done
timeout 15s supervisorctl reread
timeout 20s supervisorctl update nox_sftp_report_30s
name=nox_sftp_report_30s
state=$(timeout 8s supervisorctl status "$name" 2>&1 || :)
case "$state" in
  "$name "*RUNNING*) : ;;
  "$name "*STOPPED*|"$name "*EXITED*|"$name "*FATAL*)
    timeout 15s supervisorctl start "$name" ;;
  *) printf '%s\n' "$state"; exit 75 ;;
esac
timeout 8s supervisorctl status "$name"
for n in nox_pc_weight_rolling nox_pc_weight_extended; do
  timeout 8s supervisorctl status "$n" || :
done
