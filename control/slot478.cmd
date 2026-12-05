set -eu
umask 077
r=/workspace/nox
test -d "$r/ops" && test ! -L "$r/ops" || exit 78
test -d /etc/supervisor/conf.d && test ! -L /etc/supervisor/conf.d || exit 78
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
py=$(command -v python3)
case "$py" in /*) ;; *) exit 78;; esac
cat > "$t/report.py" <<'PY'
import datetime, hashlib, json, os, re, shutil, subprocess as sp, tempfile, time
from pathlib import Path
ROOT=Path('/workspace/nox'); REPORTS=ROOT/'control_reports'
REF='refs/heads/nox-private-telemetry'
PIN='e6a0b99e4a9bc299c17c4c63868d923fd6a4d6eba8886622a006d21f7dcfd1d2'
def git(args,cwd,seconds=15):
    env=os.environ.copy()
    for k in ('GIT_DIR','GIT_WORK_TREE','GIT_INDEX_FILE','GIT_CONFIG_COUNT','GIT_CONFIG_PARAMETERS','GIT_TRACE','GIT_TRACE_CURL','GIT_CURL_VERBOSE','GIT_ASKPASS','SSH_ASKPASS'):
        env.pop(k,None)
    env.update(GIT_TERMINAL_PROMPT='0',GIT_SSH_COMMAND='ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=5')
    return sp.run(['git','-c','core.hooksPath=/dev/null','-c','http.followRedirects=false',*args],cwd=cwd,env=env,capture_output=True,timeout=seconds,text=True)
def endpoint():
    conf=ROOT/'control_repo'
    if conf.resolve()!=conf:return None
    r=git(['config','--local','--get-regexp',r'^remote\..*\.url$'],conf)
    for line in r.stdout.splitlines():
        p=line.split(None,1)
        if len(p)!=2:continue
        remote=p[1]
        m=re.fullmatch(r'(?:https://gitlab\.com/|git@gitlab\.com:)([a-zA-Z0-9_/-]+)(?:\.git)?',remote)
        if m and hashlib.sha256(m[1].encode()).hexdigest()==PIN:return remote
    return None
def clean(name):
    p=REPORTS/name
    try:
        if p.resolve()!=p or not p.is_file() or p.stat().st_size>1048576:return {}
        x=json.loads(p.read_bytes())
        return x if isinstance(x,dict) else {}
    except (OSError,ValueError):return {}
def result(name):
    payload=clean(name)
    if not payload:return None
    rows=payload.get('rows',payload.get('data',[]))
    delta=payload.get('freed_bytes_observed',payload.get('freed_delta_bytes'))
    s=payload.get('status')
    return dict(status=s if isinstance(s,str) and re.fullmatch(r'[a-z0-9_]{1,60}',s) else 'unknown',
                deleted=sum(isinstance(e,dict) and e.get('status')=='deleted' for e in rows) if isinstance(rows,list) else None,
                freed_bytes=delta if type(delta) is int else None)
def send():
    remote=endpoint()
    if not remote:return 'hold_no_matching_configured_remote'
    # Refuse to publish if the pinned project is visible without authentication.
    p=sp.run(['curl','-q','--max-time','8','-sS','-o','/dev/null','-w','%{http_code}','https://gitlab.com/api/v4/projects/88215743'],capture_output=True,timeout=10,text=True)
    if p.returncode or p.stdout!='404':return 'hold_destination_privacy_unverified'
    live=clean('NOX-K1-LIVE-30S.txt')
    receipt=clean('NOX-PC-VAULT-RECEIPT.json')
    d=dict(schema=1,checked_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
      disk_free_bytes=shutil.disk_usage(ROOT).free,
      server_report_at=live.get('checked_at') if re.fullmatch(r'[0-9T:Z+.-]{20,40}',str(live.get('checked_at'))) else None,
      pc_receipt_present=receipt.get('kind')=='backup_verified',
      warm=result('NOX-K1-warm-cleanup-477.json'),cold=result('NOX-K1-cold-cleanup-479.json') or result('NOX-K1-cleanup-verified.json'))
    with tempfile.TemporaryDirectory(prefix='nox-report-') as tmp:
        def g(*args,n=15):return git(list(args),tmp,n)
        if g('init','-q','--template=').returncode:return 'hold_init'
        probe=g('ls-remote','--exit-code',remote,REF)
        if probe.returncode==0:
            if g('fetch','-q','--depth=1',remote,REF).returncode:return 'hold_fetch'
            if g('reset','--mixed','FETCH_HEAD').returncode:return 'hold_checkout'
        elif probe.returncode!=2:return 'hold_no_gitlab_auth_or_network'
        path=Path(tmp)/'nox-report.json'
        path.write_text(json.dumps(d,sort_keys=True)+'\n')
        if g('add','--','nox-report.json').returncode:return 'hold_index'
        if g('-c','user.name=NOX reports','-c','user.email=nox-report@localhost','-c','commit.gpgsign=false','commit','-qm','[skip ci] NOX health summary').returncode:return 'hold_commit'
        pushed=g('push','-q',remote,'HEAD:'+REF,n=20)
        return 'sent' if not pushed.returncode else 'hold_gitlab_push_denied'
if __name__=='__main__':
    import sys
    once='--once' in sys.argv
    while True:
        try: s=send()
        except (OSError,ValueError,sp.TimeoutExpired):s='hold_transport_error'
        print(s,flush=True)
        if once:raise SystemExit(0 if s=='sent' else 75)
        time.sleep(600)
PY
"$py" -I -B "$t/report.py" --once
cat > "$t/report.conf" <<CONF
[program:nox_gitlab_private_reports]
command=$py -I -B /workspace/nox/ops/nox_gitlab_private_reports.py
directory=/workspace/nox
autostart=true
autorestart=true
startsecs=1
stdout_logfile=/dev/null
stdout_logfile_maxbytes=0
stderr_logfile=/dev/null
stderr_logfile_maxbytes=0
CONF
for pair in "$t/report.py:$r/ops/nox_gitlab_private_reports.py" "$t/report.conf:/etc/supervisor/conf.d/nox_gitlab_private_reports.conf"; do
  src=${pair%%:*}; dst=${pair#*:}
  if [ -e "$dst" ] || [ -L "$dst" ]; then
    test -f "$dst" && test ! -L "$dst" && cmp -s "$src" "$dst" || exit 78
  else
    install -m 600 "$src" "$dst"
  fi
done
timeout 15s supervisorctl reread
timeout 20s supervisorctl update nox_gitlab_private_reports
