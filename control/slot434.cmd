set -eu
umask 077
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
rc=0
python3 -I - > "$t/receipt.json" <<'PY' || rc=$?
import datetime, fcntl, json, os, re, shutil, subprocess, sys, time, urllib.request
from pathlib import Path
root=Path('/workspace/nox')
state=root/'state'
expected=root/'razum'/'razum_service.py'
res={'slot':'slot434','mode':'targeted_existing_chat_restart','stack_replaced':False,'training_started':False}
until=1796428620
class Hold(Exception): pass
def cmd(*args,timeout=4):
    p=subprocess.run(args,capture_output=True,text=True,timeout=timeout,check=False)
    if p.returncode: raise Hold('service_or_socket_query_failed')
    return p.stdout
def status(full=False):
    p=subprocess.run(['supervisorctl','status'],capture_output=True,text=True,timeout=5,check=False)
    out={}
    for line in p.stdout.splitlines():
        m=re.fullmatch(r'([A-Za-z0-9_.:-]+)\s+(RUNNING|STARTING|STOPPED|BACKOFF|FATAL|EXITED|UNKNOWN)(?:\s+(.*))?',line)
        if not m: continue
        name,kind,tail=m.groups()
        pid=re.match(r'pid (\d+),',tail or '')
        out[name]=(kind,int(pid[1]) if pid else None)
    if not out: raise Hold('supervisor_status_unavailable')
    return out
def listeners(port):
    s=cmd('ss','-H','-ltnp',f'sport = :{port}')
    return {int(i) for i in re.findall(r'pid=(\d+)',s)}
def proc_start(pid):
    return (Path('/proc')/str(pid)/'stat').read_text().rsplit(')',1)[1].split()[19]
def matches(pid):
    p=Path('/proc')/str(pid)
    exe=Path(os.readlink(p/'exe')).name
    argv=(p/'cmdline').read_bytes().split(b'\0')
    if not re.fullmatch(r'python[0-9.]*',exe): return False
    args=iter(argv[1:])
    for arg in args:
        if arg in (b'-I',b'-B',b'-u',b'-E',b'-s',b'-S',b'-Es',b'-IB'): continue
        return os.fsdecode(arg)==str(expected)
    return False
def health(port,path):
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(f'http://127.0.0.1:{port}{path}',timeout=2) as r:
        j=json.loads(r.read(65536))
    return j.get('ok') is True and isinstance(j.get('brain'),dict) and isinstance(j.get('ts'),(float,int)) and abs(time.time()-j['ts'])<30
def ready():
    return health(8790,'/health') and health(8080,'/v7/health')
def main():
    if time.time()>=until: raise Hold('request_expired')
    if state.resolve()!=state or not state.is_dir(): raise Hold('state_path_not_verified')
    res['train_gate_present']=(state/'TRAIN_OK').is_file()
    res['disk_free_bytes']=shutil.disk_usage(root).free
    ss=status()
    for name in ('nox_selfwork','nox_self_build','nox_bringup_watch','nox_control_poll'):
        res[name]=ss.get(name,('NOT_OBSERVED',None))[0]
    if not expected.is_file(): raise Hold('chat_entrypoint_not_verified')
    with os.fdopen(os.open(state/'cascade_restart.lock',os.O_WRONLY|os.O_CREAT|os.O_NOFOLLOW,0o600),'a') as lock:
        try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError: raise Hold('cascade_restart_already_in_progress')
        lp=listeners(8790); web=listeners(8080)
        if len(lp)!=1 or not web: raise Hold('chat_listeners_not_unique')
        old=next(iter(lp)); birth=proc_start(old)
        owner=[n for n,(s,p) in ss.items() if s=='RUNNING' and p==old]
        if len(owner)!=1 or any(x in owner[0].lower() for x in ('all','watch','gateway','body','self')) or not matches(old):
            raise Hold('chat_not_exact_supervised_backend')
        name=owner[0]
        if not ready(): raise Hold('pre_restart_health_not_verified')
        for _ in range(2):
            if cmd('ss','-H','-tn','state','established','sport = :8790').strip():
                raise Hold('active_chat_connections')
            time.sleep(.25)
        if time.time()>=until or listeners(8790)!={old} or proc_start(old)!=birth or status().get(name)!=('RUNNING',old) or not matches(old):
            raise Hold('chat_identity_changed')
        res['restart_requested']=True
        p=subprocess.run(['supervisorctl','restart',name],capture_output=True,text=True,timeout=25,check=False)
        res['supervisor_exit']=p.returncode
        for _ in range(15):
            try:
                now=listeners(8790)
                if len(now)==1:
                    new=next(iter(now))
                    if (new!=old or proc_start(new)!=birth) and matches(new) and status().get(name)==('RUNNING',new) and listeners(8080)==web and ready():
                        res['status']='restarted_and_health_verified'
                        return
            except (Hold,OSError,ValueError,subprocess.TimeoutExpired): pass
            time.sleep(1)
        raise Hold('restart_result_or_web_health_not_verified')
try: main()
except Hold as e: res.update(status='hold',reason=str(e))
except (OSError,ValueError,subprocess.TimeoutExpired) as e: res.update(status='hold',reason=type(e).__name__)
res['checked_at']=datetime.datetime.now(datetime.timezone.utc).isoformat()
print(json.dumps(res,sort_keys=True))
sys.exit(0 if res['status']=='restarted_and_health_verified' else 75)
PY
cat "$t/receipt.json"
if command -v rclone >/dev/null 2>&1 && timeout 8s rclone listremotes --long > "$t/remotes.txt" 2>/dev/null; then
  remote=$(awk -v wanted="${GDRIVE_REMOTE:-}" '$1 ~ /^[A-Za-z0-9_][A-Za-z0-9_-]*:$/ && $2=="drive" && (wanted=="" || wanted==$1 || wanted ":"==$1) { count++; name=$1 } END { if (count==1) print name }' "$t/remotes.txt")
  if [ -n "$remote" ]; then
    timeout 18s rclone copyto --immutable --retries 1 --low-level-retries 1 --contimeout 5s --timeout 8s --drive-root-folder-id 1A8z443yyIVPebUT4xyDCyYwsvPp4mldc "$t/receipt.json" "${remote}NOX-K1-slot434-chat-receipt.json" >/dev/null 2>&1 || true
  fi
fi

exit "$rc"
