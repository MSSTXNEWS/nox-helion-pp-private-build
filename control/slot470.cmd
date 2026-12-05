set -eu
umask 077
r=/workspace/nox
test -d "$r/ops" && test ! -L "$r/ops" && test -d /etc/supervisor/conf.d && test ! -L /etc/supervisor/conf.d || exit 78
py=$(command -v python3)
case "$py" in /*) ;; *) exit 78;; esac
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
cat > "$t/ext.py" <<'PY'
import datetime, fnmatch, hashlib, json, os, re, stat, tempfile, time
from pathlib import Path
R=Path('/workspace/nox')
REP=R/'control_reports'; STATE=R/'state/pc_weight_vault'
MAN=REP/'NOX-PC-WEIGHTS-EXTENDED.json'
MAP={
'mt-ru-en':'models/warm/Helsinki-NLP/opus-mt-ru-en',
'mt-en-ru':'models/warm/Helsinki-NLP/opus-mt-en-ru',
'nemotron-nano-4b':'models/warm/nvidia/NVIDIA-Nemotron-3-Nano-4B-GGUF',
'tlite-2.1':'models/warm/t-tech/T-lite-it-2.1-GGUF',
'nemotron-cascade-8b':'models/warm/nemotron-cascade-8b-thinking'}
SAFE=re.compile(r'[A-Za-z0-9._/-]+\.(?:gguf|safetensors|onnx|pt|pth|ckpt|bin)',re.I)
def read(p):
    if not p.exists() and not p.is_symlink():return {}
    if p.resolve()!=p or not p.is_file() or p.stat().st_size>1048576:raise ValueError('unsafe state')
    return json.loads(p.read_bytes())
def write(p,d):
    if p.parent.resolve()!=p.parent:raise ValueError('unsafe path')
    with tempfile.NamedTemporaryFile('w',dir=p.parent,delete=False) as t:
        temp=Path(t.name);json.dump(d,t,sort_keys=True);t.flush();os.fsync(t.fileno())
    try:os.replace(temp,p)
    finally:temp.unlink(missing_ok=True)
def ident(p):
    a=p.lstat()
    return [a.st_dev,a.st_ino,a.st_size,a.st_mtime_ns,a.st_ctime_ns],a
def sha(p,deadline):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(8*1024*1024),b''):
            if time.monotonic()>=deadline:raise TimeoutError()
            h.update(b)
    return h.hexdigest()
def tick():
    if REP.resolve()!=REP or STATE.resolve()!=STATE or not REP.is_dir() or not STATE.is_dir():raise ValueError('missing safe vault')
    cat=read(R/'control_repo/deploy/model_map.json')
    spec={x['name']:x for x in cat if x['name'] in MAP and x['path']==MAP[x['name']]}
    old=read(MAN)
    seen={(x['model'],x['relative']):x for x in old.get('items',[]) if x.get('model') in spec}
    cache=read(STATE/'extended-weight-cache.json')
    new={};remaining=240;end=time.monotonic()+remaining
    for model,base in MAP.items():
        if model not in spec:continue
        pats=[f.strip() for f in (spec[model].get('include') or '').split(',') if f.strip()]
        for storage,home in [('disk',R/base),('ram',Path('/dev/shm/nox')/model)]:
            if home.resolve()!=home or not home.is_dir():continue
            for gd,_,files in os.walk(home,followlinks=False):
                for f in sorted(files):
                    p=Path(gd)/f;rel=p.relative_to(home).as_posix()
                    if not SAFE.fullmatch(rel) or p.resolve()!=p or (pats and not any(fnmatch.fnmatchcase(f,x) for x in pats)):continue
                    k=(model,rel)
                    if storage=='ram' and k in seen and seen[k]['storage']=='disk' and Path(seen[k]['source']).is_file():continue
                    try:
                        sig,s=ident(p)
                        if not stat.S_ISREG(s.st_mode) or s.st_size<=0 or time.time()-max(s.st_mtime,s.st_ctime)<120:continue
                        c=cache.get(str(p),{})
                        h=c.get('sha256') if c.get('sig')==sig else sha(p,end)
                        if ident(p)[0]!=sig:continue
                    except (TimeoutError,OSError):continue
                    new[str(p)]=dict(sig=sig,sha256=h)
                    if k in seen and seen[k]['sha256']!=h:continue
                    if any(d['sha256']==h and key!=k for key,d in seen.items()):continue
                    seen[k]=dict(model=model,relative=rel,tier='warm',storage=storage,source=str(p),bytes=s.st_size,sha256=h)
                    if len(seen)>100:raise ValueError('manifest bound')
    rows=sorted(seen.values(),key=lambda x:(x['model'],x['relative']))
    write(STATE/'extended-weight-cache.json',new)
    if rows!=old.get('items'):write(MAN,dict(slot=4410,checked_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),items=rows))
    return len(rows)
if __name__=='__main__':
    import sys
    if '--once' in sys.argv:print(tick())
    else:
        while True:
            try:tick()
            except (OSError,ValueError,TypeError,KeyError) as e:print(type(e).__name__,flush=True)
            time.sleep(300)
PY
"$py" -I -m py_compile "$t/ext.py"
test -d "$r/state/pc_weight_vault" && test ! -L "$r/state/pc_weight_vault" || exit 78
cat > "$t/ext.conf" <<CONF
[program:nox_pc_weight_extended]
command=/usr/bin/nice -n 10 $py -I -B /workspace/nox/ops/nox_pc_weight_extended.py
directory=/workspace/nox
autostart=true
autorestart=true
startsecs=2
stdout_logfile=/workspace/nox/logs/pc_weight_extended.log
stdout_logfile_maxbytes=1MB
redirect_stderr=true
CONF
mkdir -p "$r/logs"
for pair in "$t/ext.py:$r/ops/nox_pc_weight_extended.py" "$t/ext.conf:/etc/supervisor/conf.d/nox_pc_weight_extended.conf"; do
  src=${pair%%:*}; dst=${pair#*:}
  if [ -e "$dst" ] || [ -L "$dst" ]; then
    test -f "$dst" && test ! -L "$dst" && cmp -s "$src" "$dst" || exit 78
  else
    install -m 600 "$src" "$dst"
  fi
done
timeout 15s supervisorctl reread
timeout 20s supervisorctl update nox_pc_weight_extended
sleep 3
timeout 8s supervisorctl status nox_pc_weight_extended
