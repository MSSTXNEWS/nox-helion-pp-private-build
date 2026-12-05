set -eu
umask 077
r=/workspace/nox
test -d "$r/control_reports" && test ! -L "$r/control_reports" || exit 78
now=$(date -u +%s)
test "$now" -lt 1796475529 || exit 75
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
cd "$r/control_repo"
for entry in '477:c909a36c401473b403b6e3ee8cbe2a880ee7cb99' '479:230cdf439f64cc4b1b88c83a5afc143071b641b2'; do
  n=${entry%%:*}; h=${entry#*:}; f=control/slot$n.cmd
  test -f "$f" && test ! -L "$f" || exit 78
  cp -- "$f" "$t/$n.cmd"
  test "$(git hash-object "$t/$n.cmd")" = "$h" || exit 78
done
cd "$r"
nice -n 10 python3 -I -B - <<'PY'
import datetime as dt, fcntl, hashlib, json, os, re, shutil, stat, subprocess as sp, tempfile, time
from pathlib import Path
R=Path('/workspace/nox'); P=R/'control_reports'; S=R/'state/pc_weight_vault'
W={'qwq-32b','qwen3-32b','gpt-oss-20b','gemma3-12b','mistral-small-24b'}
C={'glm-47':'glm-4.7-flash','opus-35b':'huihui-opus-35b'}
SAFE=re.compile(r'[A-Za-z0-9._-]+(?:/[A-Za-z0-9._-]+)*\.gguf',re.I)
SVC=re.compile(r'(?:[A-Za-z0-9_.-]+:)?[A-Za-z0-9_.-]+')
HEX=re.compile(r'[a-f0-9]{64}')
def read(p):
    if p.resolve()!=p or not p.is_file() or p.stat().st_size>1048576:raise ValueError('missing or unsafe evidence')
    return json.loads(p.read_bytes())
def models():
    receipt=read(P/'NOX-PC-VAULT-RECEIPT.json')
    age=(dt.datetime.now(dt.timezone.utc)-dt.datetime.fromisoformat(receipt['checked_at'].replace('Z','+00:00'))).total_seconds()
    if receipt.get('kind')!='backup_verified' or not 0<=age<=86400 or not isinstance(receipt['sha256'],list):raise ValueError('no_fresh_verified_pc_receipt')
    manifest=read(P/'NOX-PC-WEIGHTS-440.json')
    if manifest.get('slot')!=440 or len(manifest['items'])>100:raise ValueError('invalid manifest')
    try: ref=read(R/'state/refetch_manifest.json').get('entries',{})
    except (OSError,ValueError):ref={}
    for e in manifest['items']:
        m=e.get('model'); rel=e.get('relative'); h=e.get('sha256');tier=e.get('tier')
        if e.get('storage')!='disk' or not isinstance(rel,str) or not SAFE.fullmatch(rel) or any(t in ('.','..') for t in rel.split('/')) or not isinstance(h,str) or not HEX.fullmatch(h) or h not in receipt['sha256']:continue
        if tier=='warm' and m in W:
            if sum(x.get('model')==m and x.get('tier')=='warm' and x.get('storage')=='disk' for x in manifest['items'])!=1 or re.search(r'-\d+-of-\d+\.gguf$',rel,re.I):continue
            base=R/'models/warm'/m
        elif tier=='cold' and m in C:
            f=ref.get(m,{})
            if f.get('verified') is not True or not any(x.get('file')==rel and x.get('local_sha256')==h and x.get('size')==e['bytes'] for x in f.get('files',[])):continue
            base=R/'models/big/council'/C[m]
        else:continue
        p=base/rel
        if str(p)==e.get('source') and p.resolve()==p and p.is_file():yield p,e
def pid_status(s):
    out={}
    for line in s.splitlines():
        m=re.fullmatch(r'([\w.:-]+)\s+RUNNING\s+pid (\d+),.*',line)
        if m and SVC.fullmatch(m[1]) and not m[1].startswith('-'):out[m[1]]=int(m[2])
    return out
def ctl(*a):
    return sp.run(['supervisorctl',*a],capture_output=True,timeout=12,text=True)
def st(p):
    s=p.lstat()
    if not stat.S_ISREG(s.st_mode) or p.resolve()!=p or s.st_nlink!=1:raise ValueError('unsafe weight')
    return s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns
def holder(pid,p,k):
    q=Path('/proc')/str(pid)
    exe=Path(os.readlink(q/'exe')).name
    if exe not in ('llama-server','llama-server-cpu','llama-server-cuda'):return False
    a=(q/'cmdline').read_bytes().split(b'\0')
    v=os.fsencode(p)
    if not any((o in (b'-m',b'--model') and i+1<len(a) and a[i+1]==v) or o in (b'--model='+v,b'-m='+v) for i,o in enumerate(a)):return False
    dev=(os.major(k[0]),os.minor(k[0]))
    with (q/'maps').open(errors='replace') as f:
        return any(len(t)>4 and t[4]==str(k[1]) and tuple(int(x,16) for x in t[3].split(':'))==dev for t in map(str.split,f))
def run():
    if S.resolve()!=S or not S.is_dir():return dict(status='hold_missing_vault',stopped=[])
    with os.fdopen(os.open(S/'cleanup-auto.lock',os.O_CREAT|os.O_WRONLY|os.O_NOFOLLOW,0o600),'w') as f:
        until=time.monotonic()+80
        while True:
            try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);break
            except BlockingIOError:
                if time.monotonic()>=until:return dict(status='hold_cleanup_lock_busy',stopped=[])
                time.sleep(4)
        running=pid_status(ctl('status').stdout); stopped=[]; deadline=time.monotonic()+120
        for p,e in models():
            if time.monotonic()>=deadline:break
            try:
                k=st(p)
                if k[2]!=e['bytes'] or k[0]!=R.stat().st_dev:continue
                matched=[]
                for name,pid in running.items():
                    try:
                        if holder(pid,p,k):matched.append((name,pid))
                    except OSError:continue
                if not matched:continue
                d=hashlib.sha256()
                with p.open('rb') as src:
                    for b in iter(lambda:src.read(8*1024*1024),b''):
                        if time.monotonic()>=deadline:break
                        d.update(b)
                if d.hexdigest()!=e['sha256'] or st(p)!=k:continue
                for name,pid in matched:
                    try:
                        if pid_status(ctl('status',name).stdout).get(name)!=pid or not holder(pid,p,k):continue
                        c=ctl('stop',name)
                        check=ctl('status',name).stdout.split()
                        if c.returncode==0 and len(check)>1 and check[:2]==[name,'STOPPED']:
                            stopped.append(dict(model=e['model'],tier=e['tier'],service=name))
                    except (OSError,sp.TimeoutExpired):continue
            except (OSError,ValueError):continue
        return dict(status='stopped' if stopped else 'hold_no_exact_verified_model_holder',stopped=stopped)
if __name__=='__main__':
    try:out=run()
    except (OSError,ValueError,TypeError,KeyError,AttributeError,sp.TimeoutExpired):out=dict(status='hold_no_verified_preconditions',stopped=[])
    out.update(checked_at=dt.datetime.now(dt.timezone.utc).isoformat(),free_bytes=shutil.disk_usage(R).free)
    with tempfile.NamedTemporaryFile('w',dir=P,delete=False) as t:
        temp=Path(t.name);json.dump(out,t,sort_keys=True);t.write('\n');t.flush();os.fsync(t.fileno())
    try:os.replace(temp,P/'NOX-K1-model-stop-482.json')
    finally:temp.unlink(missing_ok=True)
    print(json.dumps(out,sort_keys=True))
    raise SystemExit(0 if out['stopped'] else 75)
PY
for n in 477 479; do
  tier=warm; if [ "$n" = 479 ]; then tier=cold; fi
  if grep -Fq "\"tier\": \"$tier\"" "$r/control_reports/NOX-K1-model-stop-482.json"; then
    bash "$t/$n.cmd" || :
  fi
done
df -h "$r"
