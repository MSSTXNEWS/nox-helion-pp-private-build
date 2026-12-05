set -eu
umask 077
r=/workspace/nox
test -d "$r/ops" && test ! -L "$r/ops" && test -d /etc/supervisor/conf.d && test ! -L /etc/supervisor/conf.d || exit 78
py=$(command -v python3)
case "$py" in /*) ;; *) exit 78;; esac
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
cat > "$t/rolling.py" <<'PY'
import datetime, fcntl, fnmatch, hashlib, json, os, re, shutil, stat, subprocess, sys, tempfile, time
from pathlib import Path
R=Path('/workspace/nox')
REP=R/'control_reports'; STATE=R/'state/pc_weight_vault'
QUEUE=REP/'NOX-PC-WEIGHTS-440.json'
COLD={'glm-47':'models/big/council/glm-4.7-flash','opus-35b':'models/big/council/huihui-opus-35b'}
WARM={'qwq-32b','qwen3-32b','gpt-oss-20b','gemma3-12b','mistral-small-24b'}
ALLOW=re.compile(r'[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*\.(gguf|safetensors|onnx|pt|pth|ckpt)',re.I)
HEX=re.compile(r'[a-f0-9]{64}')
TOOL_SHA='a027e7a8aa9f671f09cf73836585b88a6c84f532607c4680f69ecb11a0bef2f3'
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def read(p):
    if not p.exists() and not p.is_symlink():return {}
    if p.resolve()!=p or not p.is_file() or p.stat().st_size>1048576:raise ValueError('unsafe state file')
    return json.loads(p.read_bytes())
def write(p,x):
    if p.parent.resolve()!=p.parent:raise ValueError('unsafe state folder')
    with tempfile.NamedTemporaryFile('w',dir=p.parent,delete=False) as t:
        temp=Path(t.name);json.dump(x,t,sort_keys=True);t.flush();os.fsync(t.fileno())
    try:os.replace(temp,p)
    finally:temp.unlink(missing_ok=True)
def digest(p,deadline):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(8*1024*1024),b''):
            if time.monotonic()>deadline:raise TimeoutError('scan paused before exceeding IO budget')
            h.update(b)
    return h.hexdigest()
def valid_rel(s):
    return isinstance(s,str) and ALLOW.fullmatch(s) and not any(x in ('.','..') for x in s.split('/'))
def source(e):
    m=e['model']; rel=e['relative']
    if not valid_rel(rel) or not HEX.fullmatch(e['sha256']) or type(e['bytes']) is not int or e['bytes']<1:raise ValueError('invalid queue row')
    if m in COLD and e['tier']=='cold' and e['storage']=='disk':base=R/COLD[m]
    elif m in WARM and e['tier']=='warm' and e['storage']=='disk':base=R/'models/warm'/m
    elif m in WARM and e['tier']=='warm' and e['storage']=='ram':base=Path('/dev/shm/nox')/m
    else:raise ValueError('unexpected model')
    p=base/rel
    if str(p)!=e['source']:raise ValueError('unexpected source')
    return p
def scan():
    old=read(QUEUE); unchanged=read(STATE/'rolling-cache.json');cfg=read(R/'control_repo/deploy/model_map.json')
    if not isinstance(cfg,list) or old and old.get('slot')!=440:raise ValueError('unknown queue or map')
    specs={e['name']:e.get('include','') or '' for e in cfg}
    items={}
    for e in old.get('items',[]):
        source(e)
        ident=(e['model'],e['relative'])
        if ident in items and items[ident]!=e:raise ValueError('duplicate queue path')
        items[ident]=e
    cache={}; conflict=0; deadline=time.monotonic()+240
    choices=[(m,'cold','disk',R/p) for m,p in COLD.items()]+[(m,'warm','disk',R/'models/warm'/m) for m in sorted(WARM)]+[(m,'warm','ram',Path('/dev/shm/nox')/m) for m in sorted(WARM)]
    for m,tier,storage,home in choices:
        if m not in specs or not home.is_dir() or home.resolve()!=home:continue
        pats=[x.strip() for x in specs[m].split(',') if x.strip()]
        for directory,dirs,files in os.walk(home,followlinks=False):
            for f in sorted(files):
                p=Path(directory)/f; rel=p.relative_to(home).as_posix()
                if not valid_rel(rel) or p.resolve()!=p or pats and not any(fnmatch.fnmatchcase(f,x) for x in pats):continue
                try:s=p.lstat()
                except FileNotFoundError:continue
                if not stat.S_ISREG(s.st_mode) or s.st_size<1 or time.time()-max(s.st_mtime,s.st_ctime)<120:continue
                k=(m,rel)
                if storage=='ram' and k in items and items[k]['storage']=='disk' and Path(items[k]['source']).is_file():continue
                sig=[s.st_dev,s.st_ino,s.st_size,s.st_ctime_ns,s.st_mtime_ns]
                prev=unchanged.get(str(p),{})
                h=prev.get('sha256') if prev.get('signature')==sig else None
                if not isinstance(h,str) or not HEX.fullmatch(h):
                    try:h=digest(p,deadline)
                    except (TimeoutError,OSError):continue
                    try:
                        s2=p.lstat()
                        if [s2.st_dev,s2.st_ino,s2.st_size,s2.st_ctime_ns,s2.st_mtime_ns]!=sig:continue
                    except FileNotFoundError:continue
                cache[str(p)]={'signature':sig,'sha256':h}
                e=dict(model=m,tier=tier,storage=storage,source=str(p),relative=rel,bytes=s.st_size,sha256=h)
                if k in items and items[k]['sha256']!=h:
                    conflict+=1;continue
                if any(x['sha256']==h and key!=k for key,x in items.items()):continue
                items[k]=e
                if len(items)>100:raise ValueError('queue bound exceeded')
    rows=sorted(items.values(),key=lambda x:(x['tier'],x['model'],x['relative']))
    write(STATE/'rolling-cache.json',cache)
    if rows and rows!=old.get('items'):
        write(QUEUE,dict(slot=440,checked_at=now(),items=rows,missing=[m for m in sorted(set(COLD)|WARM) if not any(x['model']==m for x in rows)],total_bytes=sum(x['bytes'] for x in rows),originals_changed=False))
    return rows,conflict
def reclaim(rows):
    if (STATE/'pause-cleanup').exists():return 'paused'
    ack=read(REP/'NOX-PC-VAULT-RECEIPT.json')
    ref=read(R/'state/refetch_manifest.json')
    if ack.get('kind')!='backup_verified' or not isinstance(ack.get('sha256'),list):return 'waiting_for_pc_receipt'
    if not ref:return 'waiting_for_verified_refetch'
    found=False
    for e in rows:
        if e['tier']=='cold' and e['sha256'] in ack['sha256'] and source(e).is_file() and ref.get('entries',{}).get(e['model'],{}).get('verified') is True:
            found=True;break
    if not found:return 'no_eligible_cold_file'
    old=read(STATE/'rolling-last-cleanup.json')
    if time.time()-old.get('at_epoch',0)<1200:return 'cleanup_cooldown'
    tool=R/'ops/nox_storage_ops.py'
    if tool.resolve()!=tool or not tool.is_file() or hashlib.sha256(tool.read_bytes()).hexdigest()!=TOOL_SHA:return 'cleanup_helper_unverified'
    with os.fdopen(os.open(STATE/'cleanup-auto.lock',os.O_CREAT|os.O_WRONLY|os.O_NOFOLLOW,0o600),'w') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return 'other_cleanup_active'
        write(STATE/'rolling-last-cleanup.json',dict(at_epoch=int(time.time())))
        try:
            r=subprocess.run(['nice','-n','10',sys.executable,'-I','-B',str(tool),'evict-verified-cold'],capture_output=True,timeout=1000,text=True)
            out=json.loads(r.stdout)
        except (OSError,ValueError,subprocess.TimeoutExpired):return 'cleanup_result_unverified'
        if any(isinstance(x,dict) and x.get('status')=='deleted' for x in out.get('data',[])):
            write(REP/'NOX-K1-cleanup-verified.json',out)
        return out.get('status','cleanup_result_unverified')
def tick(allow_cleanup=False):
    for p in (REP,STATE):
        if p.resolve()!=p or not p.is_dir():raise ValueError('vault directories missing')
    rows,conflicts=scan()
    try: status=reclaim(rows) if allow_cleanup else 'scan_only'
    except (OSError,ValueError,TypeError,KeyError):status='cleanup_held_unverified_evidence'
    result=dict(source='NOX-K1',checked_at=now(),queue_files=len(rows),same_name_conflicts=conflicts,free_bytes=shutil.disk_usage(R).free,
       cleanup=status,warm_evicted=False,pc_storage='NOX/Weights')
    write(REP/'NOX-PC-VAULT-ROLLING.txt',result)
    return result
if __name__=='__main__':
    if '--once' in sys.argv:print(json.dumps(tick(),sort_keys=True))
    else:
        while True:
            try:tick(True)
            except (OSError,ValueError,TypeError,KeyError) as e: print(type(e).__name__,flush=True)
            time.sleep(300)
PY
"$py" -I -m py_compile "$t/rolling.py"
test -d "$r/state/pc_weight_vault" && test ! -L "$r/state/pc_weight_vault" || exit 78
cat > "$t/rolling.conf" <<CONF
[program:nox_pc_weight_rolling]
command=/usr/bin/nice -n 10 $py -I -B /workspace/nox/ops/nox_pc_weight_rolling.py
directory=/workspace/nox
autostart=true
autorestart=true
startsecs=2
stdout_logfile=/workspace/nox/logs/pc_weight_rolling.log
stdout_logfile_maxbytes=1MB
redirect_stderr=true
CONF
mkdir -p "$r/logs"
for pair in "$t/rolling.py:$r/ops/nox_pc_weight_rolling.py" "$t/rolling.conf:/etc/supervisor/conf.d/nox_pc_weight_rolling.conf"; do
  src=${pair%%:*}; dst=${pair#*:}
  if [ -e "$dst" ] || [ -L "$dst" ]; then
    test -f "$dst" && test ! -L "$dst" && cmp -s "$src" "$dst" || exit 78
  else
    install -m 600 "$src" "$dst"
  fi
done
timeout 15s supervisorctl reread
timeout 20s supervisorctl update nox_pc_weight_rolling
sleep 3
timeout 8s supervisorctl status nox_pc_weight_rolling
