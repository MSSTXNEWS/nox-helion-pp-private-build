set -eu
umask 077
r=/workspace/nox
test -d "$r/ops" && test ! -L "$r/ops" || exit 78
conf=/etc/supervisor/conf.d/nox_pc_weight_vault.conf
test -d /etc/supervisor/conf.d && test ! -L /etc/supervisor/conf.d || exit 78
py=$(command -v python3)
case "$py" in /*) ;; *) exit 78;; esac
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
cat > "$t/vault.py" <<'PY'
import argparse, datetime, hashlib, json, os, re, stat, tempfile, time
from pathlib import Path
ROOT=Path('/workspace/nox')
REPORT=ROOT/'control_reports'
STATE=ROOT/'state/pc_weight_vault'
VAULT=STATE/'restored'
INBOX=STATE/'inbox'
COLD={'glm-47':'glm-4.7-flash','opus-35b':'huihui-opus-35b'}
WARM={'qwq-32b','qwen3-32b','gpt-oss-20b','gemma3-12b','mistral-small-24b'}
HEX=re.compile(r'[0-9a-f]{64}')
def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def regular(p):
    return p.resolve()==p and p.is_file() and not p.is_symlink()
def digest(p):
    if not regular(p): raise ValueError('unsafe file')
    with p.open('rb') as f:
        h=hashlib.sha256()
        for b in iter(lambda:f.read(8*1024*1024),b''): h.update(b)
        return h.hexdigest()
def read(p):
    if not regular(p) or p.stat().st_size>1048576: raise ValueError('missing or unsafe JSON')
    return json.loads(p.read_bytes())
def write(p,x):
    if p.parent.resolve()!=p.parent: raise ValueError('unsafe directory')
    with tempfile.NamedTemporaryFile(mode='w',dir=p.parent,delete=False) as f:
        tmp=Path(f.name); json.dump(x,f,sort_keys=True); f.flush(); os.fsync(f.fileno())
    try: os.replace(tmp,p)
    finally: tmp.unlink(missing_ok=True)
def config():
    for d in (REPORT,STATE,VAULT,INBOX):
        if d.resolve()!=d: raise ValueError('unsafe directory')
        d.mkdir(mode=0o700,parents=True,exist_ok=True)
    write(STATE/'paths.json',dict(schema=1,windows_relative_path=r'NOX\Weights',
       backup_manifest=str(REPORT/'NOX-PC-WEIGHTS-440.json'),
       windows_receipt=str(REPORT/'NOX-PC-VAULT-RECEIPT.json'),
       restore_request=str(REPORT/'NOX-PC-VAULT-RESTORE.json'),
       incoming_path=str(INBOX),verified_restore_path=str(VAULT),automatic_deletion=False))
def approved():
    j=read(REPORT/'NOX-PC-WEIGHTS-440.json')
    if j.get('slot')!=440 or not isinstance(j.get('items'),list): raise ValueError('invalid manifest')
    out={}
    for x in j['items']:
        n=x['model']; tier=x['tier']; h=x['sha256']; size=x['bytes']; rel=x['relative']
        if not HEX.fullmatch(h) or type(size) is not int or size<=0 or not re.fullmatch(r'[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*\.(gguf|safetensors|onnx|pt|pth|ckpt)',rel,re.I) or any(t in ('.','..') for t in rel.split('/')): raise ValueError('invalid weight')
        if not ((tier=='cold' and n in COLD) or (tier=='warm' and n in WARM)): raise ValueError('model not allowed')
        if h in out and out[h]['bytes']!=size: raise ValueError('size mismatch')
        out[h]=dict(model=n,tier=tier,sha256=h,bytes=size,relative=rel)
    return out
def backed(allowed):
    j=read(REPORT/'NOX-PC-VAULT-RECEIPT.json')
    if j.get('kind')!='backup_verified' or not isinstance(j.get('sha256'),list): return set()
    return {h for h in j['sha256'] if isinstance(h,str) and h in allowed}
def request(model):
    a=approved(); available=backed(a)
    expected={h for h,x in a.items() if x['model']==model}
    if not expected or not expected<=available: raise ValueError('not all files are verified on Windows')
    j=dict(kind='restore',created_at=now(),items=[a[h] for h in sorted(expected)])
    write(REPORT/'NOX-PC-VAULT-RESTORE.json',j)
    return len(expected)
def check():
    a=approved()
    incoming=read(REPORT/'NOX-PC-VAULT-RESTORE.json')
    if incoming.get('kind')!='restore' or not isinstance(incoming.get('items'),list): raise ValueError('invalid restore request')
    paths=[]
    for e in incoming['items']:
        h=e.get('sha256')
        if a.get(h)!=e: raise ValueError('unapproved restore entry')
        dst=VAULT/(h+'-'+Path(e['relative']).name)
        if dst.exists():
            if not regular(dst) or dst.stat().st_size!=e['bytes'] or digest(dst)!=h: raise ValueError('wrong restored file')
            paths.append(str(dst)); continue
        src=INBOX/(h+'.part')
        if not regular(src): continue
        st=src.stat()
        if st.st_size!=e['bytes'] or digest(src)!=h: continue
        new=src.stat()
        if (st.st_dev,st.st_ino,st.st_mtime_ns,st.st_size)!=(new.st_dev,new.st_ino,new.st_mtime_ns,new.st_size): continue
        try: os.link(src,dst,follow_symlinks=False)
        except FileExistsError: continue
        if not regular(dst) or digest(dst)!=h:
            dst.unlink(missing_ok=True); continue
        src.unlink()
        paths.append(str(dst))
    write(STATE/'restore-status.json',dict(checked_at=now(),verified_paths=paths,wanted=len(incoming['items'])))
    return len(paths)
def main():
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['prepare','restore','verify','watch'])
    p.add_argument('model',nargs='?')
    a=p.parse_args()
    config()
    if a.action=='prepare': return
    if a.action=='restore': print(request(a.model));return
    if a.action=='verify': print(check());return
    # Poll the fixed restore queue and validate completed objects before naming them as restored.
    changed=None
    while True:
        try:
            q=read(REPORT/'NOX-PC-VAULT-RESTORE.json')
            files=[INBOX/(i['sha256']+'.part') for i in q.get('items',[]) if isinstance(i,dict) and HEX.fullmatch(str(i.get('sha256','')))]
            snap=tuple((str(f),f.stat().st_size,f.stat().st_mtime_ns) for f in files if regular(f))
            key=(json.dumps(q,sort_keys=True),snap)
            if key!=changed and snap:
                check()
                changed=key
        except (ValueError,OSError,KeyError,TypeError): pass
        time.sleep(30)
if __name__=='__main__': main()
PY
"$py" -I -B "$t/vault.py" prepare
dest=$r/ops/nox_pc_vault.py
if [ -e "$dest" ] || [ -L "$dest" ]; then
  test -f "$dest" && test ! -L "$dest" && cmp -s "$t/vault.py" "$dest" || exit 78
else
  install -m 700 "$t/vault.py" "$dest"
fi
mkdir -p "$r/logs"
cat > "$t/vault.conf" <<EOF
[program:nox_pc_weight_vault]
command=$py -I -B /workspace/nox/ops/nox_pc_vault.py watch
directory=/workspace/nox
autostart=true
autorestart=true
startsecs=2
stdout_logfile=/workspace/nox/logs/pc_weight_vault.log
stdout_logfile_maxbytes=1MB
stderr_logfile=/workspace/nox/logs/pc_weight_vault.err
stderr_logfile_maxbytes=1MB
EOF
if [ -e "$conf" ] || [ -L "$conf" ]; then
  test -f "$conf" && test ! -L "$conf" && cmp -s "$t/vault.conf" "$conf" || exit 78
else
  install -m 600 "$t/vault.conf" "$conf"
fi
timeout 15s supervisorctl reread
timeout 20s supervisorctl update nox_pc_weight_vault
sleep 3
timeout 8s supervisorctl status nox_pc_weight_vault
printf '%s\n' 'Windows bridge receipt required; do not infer Windows connected from server supervisor.'
