set -eu
umask 077
r=/workspace/nox
test -d "$r/control_reports" && test ! -L "$r/control_reports" || exit 78
python3 -I -B - <<'PY'
import datetime as dt, fnmatch, fcntl, json, os, re, shutil, subprocess as sp, tempfile, time, urllib.error, urllib.request
from pathlib import Path
R=Path('/workspace/nox'); P=R/'control_reports'; S=R/'state'
ORDER=('nox_llama_swap','nox_swap','nox_cpu_router','nox_razum','nox_chat','nox_cascade','nox_studii','nox_web8080','nox_web')
ID=re.compile(r'[a-z0-9][a-z0-9_.-]{0,95}')
svc=re.compile(r'([A-Za-z0-9_.:-]+)\s+(RUNNING|STARTING|STOPPED|BACKOFF|FATAL|EXITED|UNKNOWN)(?:\s+.*)?$')
WEB={'nox_web8080':8080,'nox_web':8080,'nox_razum':8790,'nox_chat':8790,'nox_cascade':8790,'nox_studii':8791,'nox_llama_swap':8200,'nox_swap':8200}
def run(*a,timeout=8):return sp.run(a,capture_output=True,timeout=timeout,text=True)
def services():
    r=run('supervisorctl','status')
    return {m[1]:m[2] for line in r.stdout.splitlines() if (m:=svc.fullmatch(line))}
def listener(port):
    q=run('ss','-H','-ltn','sport = :'+str(port))
    if q.returncode:raise ValueError('listener_check_failed')
    return bool(q.stdout.strip())
def get(port,path):
    try:
        req=urllib.request.Request('http://127.0.0.1:'+str(port)+path)
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req,timeout=3) as resp:
            j=json.loads(resp.read(65536))
        return isinstance(j,dict) and j.get('ok') is True and isinstance(j.get('brain'),dict) and type(j.get('ts')) in (int,float) and abs(time.time()-j['ts'])<45
    except (OSError,ValueError,TypeError):return False
def read(p):
    if p.resolve()!=p or not p.is_file() or p.stat().st_size>1048576:raise ValueError('inventory_source_unavailable')
    return json.loads(p.read_bytes())
def inventory():
    repo=R/'control_repo/deploy'
    m=read(repo/'model_map.json')
    pol=read(repo/'nox_v4/exclusion_policy.json')
    retired={e['name'] for e in pol['retired_by_owner']}
    out=[]
    for e in m:
        name=e.get('name'); rel=Path(e['path'])
        if not isinstance(name,str) or not ID.fullmatch(name) or name in retired or rel.is_absolute() or '..' in rel.parts or not rel.parts or rel.parts[0]!='models':continue
        pats=[x.strip() for x in (e.get('include') or '').split(',') if x.strip()]
        found=0
        for home in (R/rel,Path('/dev/shm/nox')/name):
            if home.resolve()!=home or not home.is_dir():continue
            for d,_,files in os.walk(home,followlinks=False):
                for f in files:
                    p=Path(d)/f
                    if p.suffix.lower() not in ('.gguf','.safetensors','.bin','.onnx','.pt','.pth') or p.is_symlink() or (pats and not any(fnmatch.fnmatchcase(f,x) for x in pats)):continue
                    try:
                        if p.is_file() and p.stat().st_size>0:found+=1
                    except OSError:continue
        if not found:out.append(dict(alias=name,priority=e.get('priority'),state='no_matching_local_weight_not_download_authorization'))
    return sorted(out,key=lambda a:(a['priority'] if isinstance(a['priority'],int) else 999,a['alias']))
def atomic(p,x):
    with tempfile.NamedTemporaryFile('w',dir=P,delete=False) as t:
        temp=Path(t.name);json.dump(x,t,ensure_ascii=False,sort_keys=True);t.write('\n');t.flush();os.fsync(t.fileno())
    try:os.replace(temp,p)
    finally:temp.unlink(missing_ok=True)
def main():
    if S.resolve()!=S or not S.is_dir():raise ValueError('state_unavailable')
    with os.fdopen(os.open(S/'cascade_restart.lock',os.O_WRONLY|os.O_CREAT|os.O_NOFOLLOW,0o600),'a') as f:
        try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return dict(status='hold_chat_start_in_use')
        before=services()
        if not before:raise ValueError('supervisor_status_unavailable')
        launched=[]
        for n in ORDER:
            if before.get(n) not in ('STOPPED','EXITED','FATAL','BACKOFF'):continue
            if n in WEB and listener(WEB[n]):continue
            now=services()
            if now.get(n) not in ('STOPPED','EXITED','FATAL','BACKOFF'):continue
            try:p=run('supervisorctl','start',n,timeout=12); launched.append(dict(name=n,requested=p.returncode==0))
            except sp.TimeoutExpired:launched.append(dict(name=n,requested=None))
        flags={}
        for _ in range(6):
            flags=dict(cascade_health=get(8790,'/health'),web_health=get(8080,'/v7/health'))
            if all(flags.values()):break
            time.sleep(2)
        out=dict(status='baseline_health_verified' if all(flags.values()) else 'hold_chat_health_unverified',started=launched,health=flags,services={n:s for n,s in services().items() if n in ORDER},training_requested=False,download_requested=False)
        try:
            absent=inventory()
            atomic(P/'NOX-K1-missing-models-487.json',dict(checked_at=dt.datetime.now(dt.timezone.utc).isoformat(),items=absent,definition='no matching local weight in disk or known RAM cache, not a package integrity check'))
            out['missing_aliases_count']=len(absent)
        except (OSError,TypeError,KeyError,ValueError) as e:out['inventory']=type(e).__name__
        return out
try:d=main()
except (OSError,ValueError,sp.TimeoutExpired) as e:d=dict(status='hold',reason=type(e).__name__)
d.update(checked_at=dt.datetime.now(dt.timezone.utc).isoformat(),disk_free_bytes=shutil.disk_usage(R).free)
atomic(P/'NOX-K1-bringup-487.json',d)
print(json.dumps(d,sort_keys=True))
PY
