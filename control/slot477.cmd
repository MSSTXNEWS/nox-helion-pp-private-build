set -eu
umask 077
r=/workspace/nox
test -d "$r/control_reports" && test ! -L "$r/control_reports" || exit 78
now=$(date -u +%s)
if [ "$now" -ge 1796475304 ]; then
  echo 'HOLD: warm cleanup request expired'
  exit 75
fi
nice -n 10 python3 -I -B - <<'PY'
import datetime as dt, fcntl, hashlib, json, os, re, shutil, stat, tempfile, time
from pathlib import Path
ROOT=Path('/workspace/nox')
REP=ROOT/'control_reports'
STATE=ROOT/'state/pc_weight_vault'
MODELS={'qwq-32b','qwen3-32b','gpt-oss-20b','gemma3-12b','mistral-small-24b'}
HEX=re.compile(r'[0-9a-f]{64}')
NAME=re.compile(r'[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*\.gguf',re.I)
def read(p):
    if p.resolve()!=p or not p.is_file() or p.stat().st_size>1048576: raise ValueError('missing or unsafe evidence')
    return json.loads(p.read_bytes())
def put(p,d):
    if p.parent.resolve()!=p.parent: raise ValueError('unsafe audit directory')
    with tempfile.NamedTemporaryFile('w',dir=p.parent,delete=False) as t:
        temp=Path(t.name);json.dump(d,t);t.write('\n');t.flush();os.fsync(t.fileno())
    try: os.replace(temp,p)
    finally:temp.unlink(missing_ok=True)
def stamp():return dt.datetime.now(dt.timezone.utc).isoformat()
def key(p):
    s=p.lstat()
    if not stat.S_ISREG(s.st_mode) or p.resolve()!=p: raise ValueError('unsafe file')
    return s.st_dev,s.st_ino,s.st_mtime_ns,s.st_size,s.st_nlink
def busy(p,st):
    inode=str(st[1]);device=(os.major(st[0]),os.minor(st[0]))
    for d in Path('/proc').iterdir():
        if not d.name.isdecimal():continue
        try:
            with (d/'maps').open(errors='replace') as f:
                for line in f:
                    fields=line.split(maxsplit=5)
                    if len(fields)>4 and fields[4]==inode and tuple(int(x,16) for x in fields[3].split(':'))==device:return True
            for fd in (d/'fd').iterdir():
                try: s=fd.stat()
                except FileNotFoundError:continue
                if (s.st_dev,s.st_ino)==st[:2]:return True
            if os.fsencode(p) in (d/'cmdline').read_bytes().split(b'\x00'):return True
        except (FileNotFoundError,ProcessLookupError):continue
        except PermissionError:
            try: state=(d/'stat').read_text().rsplit(')',1)[1].split()[0]
            except FileNotFoundError:continue
            if state not in ('Z','X'):raise ValueError('open-file scan incomplete')
    return False
def one(e,allowed,deadline):
    m=e['model']; rel=e['relative']; h=e['sha256']
    p=ROOT/'models/warm'/m/rel
    if not NAME.fullmatch(rel) or any(t in ('.','..') for t in rel.split('/')) or re.search(r'-\d+-of-\d+\.gguf$',rel,re.I):return 'hold_multi_file_or_unrecognized'
    if str(p)!=e['source'] or not HEX.fullmatch(h) or h not in allowed:return 'hold_unverified_pc_copy'
    if time.monotonic()>=deadline or not p.exists():return 'hold_missing_or_timeout'
    st=key(p)
    if st[0]!=ROOT.stat().st_dev or st[3]!=e['bytes'] or st[4]!=1 or busy(p,st):return 'hold_active_or_changed'
    d=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(8*1024*1024),b''):
            if time.monotonic()>=deadline:return 'hold_timeout'
            d.update(b)
    if d.hexdigest()!=h or key(p)!=st or busy(p,st):return 'hold_active_or_changed'
    put(STATE/('warm-eviction-'+h+'.json'),dict(model=m,source=str(p),windows_relative='warm/'+m+'/'+rel,sha256=h,bytes=e['bytes'],checked_at=stamp()))
    parked=Path(tempfile.mkdtemp(dir=p.parent,prefix='.nox-warm-'))/p.name
    try:
        p.rename(parked)
        if key(parked)!=st or p.exists() or busy(p,st):return 'hold_active_or_changed'
        parked.unlink()
        return 'deleted'
    finally:
        if parked.exists() and not p.exists():parked.rename(p)
        if not any(parked.parent.iterdir()):parked.parent.rmdir()
def run():
    for p in (STATE,REP):
        if not p.is_dir() or p.resolve()!=p:raise ValueError('unsafe storage directory')
    with os.fdopen(os.open(STATE/'cleanup-auto.lock',os.O_CREAT|os.O_WRONLY|os.O_NOFOLLOW,0o600),'w') as f:
        lock_deadline=time.monotonic()+80
        while True:
            try:
                fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic()>=lock_deadline:
                    return dict(status='hold',reason='shared_cleanup_lock_still_busy')
                time.sleep(4)
        receipt=read(REP/'NOX-PC-VAULT-RECEIPT.json')
        manifest=read(REP/'NOX-PC-WEIGHTS-440.json')
        age=(dt.datetime.now(dt.timezone.utc)-dt.datetime.fromisoformat(receipt['checked_at'].replace('Z','+00:00'))).total_seconds()
        if receipt.get('kind')!='backup_verified' or not 0<=age<=86400 or not isinstance(receipt['sha256'],list) or not all(HEX.fullmatch(x) for x in receipt['sha256']):raise ValueError('no fresh verified PC receipt')
        if manifest.get('slot')!=440 or len(manifest['items'])>100:raise ValueError('unexpected weight manifest')
        allowed=set(receipt['sha256']); rows=[]; before=shutil.disk_usage(ROOT).free; deadline=time.monotonic()+120
        for model in sorted(MODELS):
            group=[e for e in manifest['items'] if e.get('model')==model and e.get('tier')=='warm' and e.get('storage')=='disk']
            if not group:continue
            if len(group)!=1:status='hold_multi_file'
            else:
                try:status=one(group[0],allowed,deadline)
                except (OSError,ValueError,TypeError,KeyError):status='hold_unsafe_or_unavailable'
            rows.append(dict(model=model,status=status,bytes=group[0]['bytes'] if status=='deleted' else 0))
        return dict(status='finished' if any(r['status']=='deleted' for r in rows) else 'hold_no_eligible_file',rows=rows,freed_bytes_observed=shutil.disk_usage(ROOT).free-before)
if __name__=='__main__':
    try: result=run()
    except (OSError,ValueError,TypeError,KeyError,AttributeError) as e:
        result=dict(status='hold',reason=type(e).__name__)
    result.update(checked_at=stamp(),free_bytes=shutil.disk_usage(ROOT).free)
    put(REP/'NOX-K1-warm-cleanup-477.json',result)
    print(json.dumps(result,sort_keys=True))
    raise SystemExit(75 if result['status'].startswith('hold') else 0)
PY
