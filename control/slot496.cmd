#!/bin/bash
set -euo pipefail
umask 077
[[ "$(date -u +%Y%m%d)" == 20261205 ]] || { echo NOX_REPORT_INSTALL_EXPIRED; exit 64; }
r=/workspace/nox
[[ "$(hostname -s)" == C && "$(hostname)" == C.62038702 || "$(hostname -s)" == C.62038702 || "$(hostname)" == C.62038702 ]] || { echo NOX_WRONG_HOST; exit 64; }
d="$r/state/github-live-30s-public-v2"
install -d -m 700 "$d"
[[ "$(realpath "$d")" == "$d" && -O "$d" ]] || exit 65
t=$(mktemp "$d/.worker.XXXXXX")
trap 'rm -f -- "$t"' EXIT
cat > "$t" <<'PY'
import datetime as dt, hashlib, json, os, re, shlex, shutil, stat, subprocess as sp, sys, tempfile, time
from urllib.parse import urlsplit, unquote
from pathlib import Path
R=Path('/workspace/nox')
P=R/'control_reports'
URL=None
DEST='MSSTXNEWS/nox-helion-pp-private-build'
DEST_ID=1433231772
DEST_URL='https://github.com/'+DEST+'.git'
REF='refs/heads/nox-live-30s-public'
MARK='nox.public.live.v1'
SERVICES=('nox_control_poll','nox_sftp_report_30s','nox_cascade','nox_web_organ')
ENV=dict(os.environ, GIT_TERMINAL_PROMPT='0', GH_PROMPT_DISABLED='1', GCM_INTERACTIVE='Never', GIT_ASKPASS='/bin/false',
         GIT_CONFIG_SYSTEM=os.environ.get('GIT_CONFIG_SYSTEM','/etc/gitconfig'))
for k in tuple(ENV):
    if k.startswith(('GIT_TRACE','GIT_CONFIG_')) and k not in ('GIT_CONFIG_SYSTEM','GIT_CONFIG_GLOBAL'):
        ENV.pop(k,None)
ENV.pop('GIT_CURL_VERBOSE',None)
ENV['GIT_SSH_COMMAND']='ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=5'
def cmd(*args, inp=None, timeout=7, cwd=None, git_auth=False):
    p=sp.run(args,input=inp,text=True,stdout=sp.PIPE,stderr=sp.DEVNULL,
             timeout=timeout,cwd=cwd,env=(dict(ENV,NOX_GH_USER=SELECTED[0],NOX_GH_TOKEN=SELECTED[1]) if git_auth and SELECTED else ENV))
    return p.returncode,p.stdout.strip()
def ok(*args, **kw):
    rc,s=cmd(*args,**kw)
    if rc: raise RuntimeError('command_failed')
    return s
def stored():
    path=Path.home()/'.config/nox-report/github.credentials'
    try:
        fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        with os.fdopen(fd,'r',encoding='utf-8') as f:
            v=os.fstat(f.fileno())
            if not stat.S_ISREG(v.st_mode) or v.st_uid!=os.geteuid() or v.st_mode&0o077:
                raise RuntimeError('credential_store_permissions')
            raw=f.read(4097)
    except OSError:
        raise RuntimeError('existing_report_credential_missing') from None
    if len(raw)>4096:raise RuntimeError('credential_store_size')
    for line in raw.splitlines():
        p=urlsplit(line)
        user=unquote(p.username or '')
        tok=unquote(p.password or '')
        if p.scheme=='https' and p.netloc.endswith('@github.com') and p.hostname=='github.com':
            if re.fullmatch('[a-zA-Z0-9-]{1,39}',user) and re.fullmatch('[a-zA-Z0-9_]{20,255}',tok):
                return user,tok
    raise RuntimeError('existing_report_credential_missing')
def credentials():
    pairs=[]
    try:
        rc,out=cmd('git','credential','fill',inp='protocol=https\nhost=github.com\npath='+DEST+'.git\n\n',cwd='/')
        d=dict(l.split('=',1) for l in out.splitlines() if '=' in l)
        if not rc and re.fullmatch('[a-zA-Z0-9_.-]{1,39}',d.get('username','')) and re.fullmatch('[a-zA-Z0-9_]{20,255}',d.get('password','')):
            pairs.append((d['username'],d['password']))
    except (OSError,ValueError,sp.TimeoutExpired):
        pass
    try:
        x=stored()
        if x not in pairs:pairs.append(x)
    except (OSError,ValueError,RuntimeError):
        pass
    return pairs
SELECTED=None
TRANSPORT='native'
SSH_URL='git@github.com:'+DEST+'.git'
def git_credential():
    if len(sys.argv)!=4 or sys.argv[3]!='get':return 0
    d=dict(l.split('=',1) for l in sys.stdin.read(4096).splitlines() if '=' in l)
    if d.get('protocol')!='https' or d.get('host')!='github.com' or d.get('path')!=DEST+'.git' or sys.argv[2]!=DEST+'.git':
        return 0
    user=os.environ.get('NOX_GH_USER')
    tok=os.environ.get('NOX_GH_TOKEN')
    if user and tok:print('username='+user+'\npassword='+tok)
    return 0
def local(name):
    try:
        p=P/name
        if p.resolve()!=p or not p.is_file():return {}
        with p.open('rb') as f:s=f.read(1048577)
        x=json.loads(s) if len(s)<=1048576 else {}
        return x if isinstance(x,dict) else {}
    except (ValueError,OSError):return {}
def counts(inv,d):
    missing={x['alias'] for x in inv.get('items',[]) if isinstance(x,dict)
             and isinstance(x.get('alias'),str)}
    verified=set(); held=set()
    for x in d.get('rows',[]):
        if not isinstance(x,dict) or not isinstance(x.get('alias'),str) or x['alias'] not in missing:continue
        if x.get('status')=='verified_weight_only':verified.add(x['alias'])
        elif str(x.get('status','')).startswith('hold'):held.add(x['alias'])
    return dict(last_inventory_missing=len(missing) if isinstance(inv.get('items'),list) else None,
        verified_weights_in_run=len(verified) if d else None,
        still_unconfirmed=len(missing-verified) if isinstance(inv.get('items'),list) else None,
        held_in_run=len(held-verified) if d else None,
        workers_selected=d['selected_workers'] if type(d.get('selected_workers')) is int else None,
        download_status=d['status'] if d.get('status') in ('downloading','finished','hold') else 'unknown',
        hold_reason=d.get('reason') if d.get('reason') in ('swap_enabled','inventory_expired','preflight_incomplete','verified_tmpfs_required','cgroup_budget_unknown','cgroup_path_unknown','ram_pressure_after_inventory') else None,
        packages_activated=None)
def snapshot():
    rc,s=cmd('supervisorctl','status',*SERVICES,timeout=4)
    states={}
    for line in s.splitlines():
        p=line.split()
        if len(p)>=2 and p[0] in SERVICES and p[1] in ('RUNNING','STOPPED','STARTING','STOPPING','BACKOFF','FATAL','EXITED','UNKNOWN'):
            states[p[0]]=p[1]
    dl=counts(local('NOX-K1-missing-models-487.json'),local('NOX-K1-download-489.json'))
    return dict(schema=MARK,generated_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
        cascade_status=states.get('nox_cascade','UNKNOWN'),download=dl)
def publish(data,url,custom_credential=False):
    if not url:raise RuntimeError('missing_publish_target')
    with tempfile.TemporaryDirectory(prefix='nox-snapshot-') as tmp:
        def git(*args,**kw):
            helper='!'+shlex.join((sys.executable,'-I','-B',os.path.realpath(__file__),'--git-credential',url.removeprefix('https://github.com/')))
            extra=('-c','credential.helper=','-c','credential.useHttpPath=true','-c','credential.helper='+helper) if custom_credential else ()
            return ok('git','-c','http.followRedirects=false','-c','core.hooksPath=/dev/null',*extra,*args,cwd=tmp,git_auth=custom_credential,**kw)
        git('init','-q','--object-format=sha1')
        old=git('ls-remote','--refs',url,REF)
        tip=''
        if old:
            cols=old.split()
            if len(cols)!=2 or cols[1]!=REF or not re.fullmatch('[0-9a-f]{40}',cols[0]):
                raise RuntimeError('unexpected_ref')
            tip=cols[0]
            git('fetch','-q','--depth=1','--no-tags',url,REF)
            if (git('rev-parse','FETCH_HEAD')!=tip or git('ls-tree','--name-only',tip)!='latest.json'
                or not git('cat-file','-p',tip).split('\n\n',1)[-1].startswith('[skip ci] NOX live snapshot')
                or json.loads(git('show',tip+':latest.json')).get('schema')!=MARK):
                raise RuntimeError('ref_not_owned')
        Path(tmp,'latest.json').write_text(json.dumps(data,sort_keys=True,allow_nan=False)+'\n')
        git('add','--','latest.json')
        tree=git('write-tree')
        commit=git('-c','user.name=NOX Reporter','-c','user.email=nox-reporter@users.noreply.github.com',
                   'commit-tree',tree,'-m','[skip ci] NOX live snapshot')
        git('push','-q','--force-with-lease='+REF+':'+tip,url,commit+':'+REF,timeout=8)
        return commit
def deliver(data):
    global SELECTED,TRANSPORT
    order=(TRANSPORT,)+tuple(x for x in ('native','saved','ssh') if x!=TRANSPORT)
    failures=[]
    for mode in order:
        url=SSH_URL if mode=='ssh' else DEST_URL
        variants=credentials() if mode=='saved' else [None]
        for SELECTED in variants:
            try:
                commit=publish(data,url,mode=='saved')
                TRANSPORT=mode
                SELECTED=None
                return commit
            except (OSError,ValueError,TypeError,RuntimeError,sp.TimeoutExpired) as e:
                if isinstance(e,RuntimeError) and str(e) in ('ref_not_owned','unexpected_ref'):
                    SELECTED=None
                    raise
                failures.append(mode)
    SELECTED=None
    raise RuntimeError('no_existing_transport_can_push:'+','.join(dict.fromkeys(failures)))
def main():
    once='--once' in sys.argv
    fails=0
    while True:
        start=time.monotonic()
        try:
            print('NOX_GITHUB_REPORT_OK '+deliver(snapshot()),flush=True)
            fails=0
        except (OSError,ValueError,TypeError,RuntimeError,sp.TimeoutExpired) as e:
            fails+=1
            reason=str(e) if isinstance(e,RuntimeError) else type(e).__name__
            print('NOX_GITHUB_REPORT_HOLD '+reason,flush=True)
            if once:return 1
        if once:return 0
        time.sleep(max(1,(30 if not fails else min(300,30*2**min(4,fails-1)))-(time.monotonic()-start)))
if __name__=='__main__':raise SystemExit(git_credential() if len(sys.argv)>1 and sys.argv[1]=='--git-credential' else main())
PY
py=$(command -v python3)
"$py" -I -B -c 'import sys; compile(open(sys.argv[1],"rb").read(),sys.argv[1],"exec")' "$t"
if [[ -f "$d/worker.py" ]]; then cmp -s "$t" "$d/worker.py" || { echo NOX_WORKER_ALREADY_EXISTS_DIFFERENT; exit 66; }; else mv -T -- "$t" "$d/worker.py"; fi
conf=/etc/supervisor/conf.d/nox_github_report_public_30s.conf
if [[ -e "$conf" ]]; then
    supervisorctl status nox_github_report_public_30s
    exit
fi
# Check the actual remote before adding a persistent service.
"$py" -I -B "$d/worker.py" --once
[[ -d /etc/supervisor/conf.d && ! -L "$conf" ]] || { echo NOX_SUPERVISOR_CONFIG_PATH_UNAVAILABLE; exit 67; }
c=$(mktemp /etc/supervisor/conf.d/.nox-live-XXXXXX)
trap 'rm -f -- "$t" "$c"' EXIT
cat > "$c" <<EOF
[program:nox_github_report_public_30s]
command=$py -I -B $d/worker.py
directory=$d
autostart=true
autorestart=true
startsecs=2
stdout_logfile=$d/publisher.log
stdout_logfile_maxbytes=128KB
stdout_logfile_backups=0
redirect_stderr=true
EOF
ln -- "$c" "$conf"
supervisorctl reread
supervisorctl add nox_github_report_public_30s
supervisorctl status nox_github_report_public_30s || true
