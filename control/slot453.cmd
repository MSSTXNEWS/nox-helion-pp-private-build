set -eu
umask 077
r=/workspace/nox
test -d "$r/ops" && test ! -L "$r/ops" && test -d "$r/control_reports" && test ! -L "$r/control_reports" || exit 78
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
cat > "$t/ops.py" <<'PY'
import argparse, datetime, hashlib, json, os, re, shutil, stat, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT=Path('/workspace/nox')
SHM=Path('/dev/shm')
FOLDER='1Vohj6L_efTPzyaMhkXjgQo5kvLGhdPqZ'
HEX=re.compile(r'[0-9a-f]{64}')
COLD={'glm-47':'glm-4.7-flash','opus-35b':'huihui-opus-35b'}
SAFE=re.compile(r'[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*\.(gguf|safetensors|onnx|pt|pth|ckpt)',re.I)
def read(p):
    if p.resolve()!=p or not p.is_file() or p.stat().st_size>1048576: raise ValueError('missing or unsafe evidence')
    return json.loads(p.read_bytes())
def put(path,obj):
    if path.parent.resolve()!=path.parent: raise ValueError('unsafe output directory')
    with tempfile.NamedTemporaryFile('w',dir=path.parent,delete=False) as t:
        temp=Path(t.name);json.dump(obj,t,sort_keys=True);t.flush();os.fsync(t.fileno())
    try: os.replace(temp,path)
    finally: temp.unlink(missing_ok=True)
def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(8*1024*1024),b''): h.update(b)
    return h.hexdigest()
def key(p):
    st=p.lstat()
    if not stat.S_ISREG(st.st_mode) or p.resolve()!=p: raise ValueError('unsafe file')
    return st.st_dev,st.st_ino,st.st_mtime_ns,st.st_size,st.st_nlink
def timestamp():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def manifest():
    j=read(ROOT/'control_reports/NOX-PC-WEIGHTS-440.json')
    if j.get('slot')!=440 or len(j.get('items',[]))>100:raise ValueError('bad weight manifest')
    a={}
    for e in j['items']:
        h=e['sha256'];f=e['relative']
        if not HEX.fullmatch(h) or not SAFE.fullmatch(f) or any(t in ('.','..') for t in f.split('/')) or type(e['bytes']) is not int or e['bytes']<1:raise ValueError('bad weight entry')
        if h in a and a[h]!=e:raise ValueError('ambiguous SHA')
        a[h]=e
    return a
def drive_copy(e,temp):
    status=read(ROOT/'control_reports/slot437-storage-drive.txt')
    if status.get('status')!='roundtrip_verified' or status.get('scope')!='owner_private_drive': raise ValueError('Drive probe unconfirmed')
    b=ROOT/'bin/rclone';conf=ROOT/'state/rclone/rclone.conf'
    if not b.is_file() or b.resolve()!=b or not conf.is_file() or conf.resolve()!=conf or conf.stat().st_mode&0o077: raise ValueError('dedicated Drive profile unavailable')
    obj='gdrive:weights/'+e['sha256']+'/'+Path(e['relative']).name
    c=subprocess.run([str(b),'--config',str(conf),'copyto',obj,str(temp),'--drive-root-folder-id',FOLDER,'--contimeout','5s','--timeout','20s','--retries','1','--low-level-retries','1'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=86400)
    if c.returncode:raise ValueError('Drive fetch failed')
def ram_available():
    flag=subprocess.run(['findmnt','-n','-o','FSTYPE','-T',str(SHM)],capture_output=True,text=True,timeout=3)
    if flag.returncode or flag.stdout.strip()!='tmpfs':raise ValueError('RAM target is not tmpfs')
    result=int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))*1024
    for limit,used in [('/sys/fs/cgroup/memory.max','/sys/fs/cgroup/memory.current'),('/sys/fs/cgroup/memory/memory.limit_in_bytes','/sys/fs/cgroup/memory/memory.usage_in_bytes')]:
        if Path(limit).is_file() and Path(used).is_file():
            cap=Path(limit).read_text().strip()
            if cap.isdecimal(): result=min(result,max(0,int(cap)-int(Path(used).read_text())))
    return min(result,shutil.disk_usage(SHM).free)
def restore(source,target,hashes):
    a=manifest(); entries=[a[x] for x in dict.fromkeys(hashes)]
    if not entries or len(entries)>10: raise ValueError('choose one to ten verified files')
    base=SHM if target=='ram' else ROOT
    available=ram_available() if target=='ram' else shutil.disk_usage(ROOT).free
    if sum(e['bytes'] for e in entries)+(16*2**30 if target=='ram' else 2**30)>available: raise ValueError('not enough free space including reserve')
    dest=base/('nox-weight-restore' if target=='ram' else 'state/weight_restore')
    if dest.resolve()!=dest: raise ValueError('unsafe target')
    dest.mkdir(parents=True,mode=0o700,exist_ok=True)
    def one(e):
        h=e['sha256']; filename=Path(e['relative']).name
        dst=dest/(h+'-'+filename)
        if dst.exists():
            if key(dst)[3]!=e['bytes'] or digest(dst)!=h: raise ValueError('existing copy does not match')
            return str(dst)
        with tempfile.TemporaryDirectory(dir=dest,prefix='.restore-') as td:
            p=Path(td)/filename
            if source=='drive': drive_copy(e,p)
            else:
                f=ROOT/'state/pc_weight_vault/restored'/(h+'-'+filename)
                if key(f)[3]!=e['bytes']: raise ValueError('verified PC return not yet available')
                shutil.copyfile(f,p)
            if key(p)[3]!=e['bytes'] or digest(p)!=h: raise ValueError('download checksum mismatch')
            os.link(p,dst,follow_symlinks=False)
        return str(dst)
    with ThreadPoolExecutor(max_workers=10) as pool:return list(pool.map(one,entries))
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
def evict():
    a=manifest()
    receipt=read(ROOT/'control_reports/NOX-PC-VAULT-RECEIPT.json')
    ref=read(ROOT/'state/refetch_manifest.json')
    if receipt.get('kind')!='backup_verified' or not isinstance(receipt.get('sha256'),list): raise ValueError('no verified PC copy')
    expected=[e for h,e in a.items() if h in receipt['sha256'] and e['tier']=='cold' and e['model'] in COLD and e['storage']=='disk']
    audit=ROOT/'state/pc_weight_vault/eviction'
    if audit.resolve()!=audit:raise ValueError('unsafe audit directory')
    audit.mkdir(mode=0o700,parents=True,exist_ok=True)
    def one(e):
        h=e['sha256']; model=e['model']; rel=e['relative']
        p=ROOT/'models/big/council'/COLD[model]/rel
        proof=ref.get('entries',{}).get(model,{})
        if str(p)!=e['source'] or proof.get('verified') is not True:
            return dict(model=model,status='hold_no_verified_restore')
        f=next((x for x in proof.get('files',[]) if x.get('file')==rel),{})
        if f.get('local_sha256')!=h or f.get('size')!=e['bytes']:
            return dict(model=model,status='hold_restore_mismatch')
        try:
            st=key(p)
            if st[3]!=e['bytes'] or st[4]!=1 or busy(p,st) or digest(p)!=h or key(p)!=st or busy(p,st):
                return dict(model=model,status='hold_in_use_or_changed')
            put(audit/(h+'.json'),dict(model=model,source=str(p),checksum=h,bytes=e['bytes'],pc_copy_verified=True,refetch_verified=True,authorized_at=timestamp()))
            td=Path(tempfile.mkdtemp(dir=p.parent,prefix='.verified-pc-eviction-'))
            saved=td/p.name;p.rename(saved)
            try:
                if key(saved)!=st or p.exists() or busy(p,st):
                    return dict(model=model,status='hold_in_use_or_changed')
                saved.unlink()
                return dict(model=model,status='deleted',bytes=e['bytes'])
            finally:
                if saved.exists() and not p.exists(): saved.rename(p)
                if not any(td.iterdir()):td.rmdir()
        except (ValueError,OSError) as exc:return dict(model=model,status='hold_file_not_verified',reason=type(exc).__name__)
    before=shutil.disk_usage(ROOT).free
    with ThreadPoolExecutor(max_workers=10) as pool:out=list(pool.map(one,expected))
    return dict(status='finished' if out else 'hold_no_eligible_cold_copies',data=out,freed_delta_bytes=shutil.disk_usage(ROOT).free-before,warm_untouched=True,checked_at=timestamp())
def main():
    p=argparse.ArgumentParser()
    s=p.add_subparsers(dest='task',required=True)
    r=s.add_parser('restore');r.add_argument('source',choices=['drive','pc']);r.add_argument('target',choices=['ram','disk']);r.add_argument('sha256',nargs='+')
    s.add_parser('evict-verified-cold')
    a=p.parse_args()
    try:
        if a.task=='restore':d=dict(status='restored',paths=restore(a.source,a.target,a.sha256))
        else:d=evict()
    except (OSError,ValueError,KeyError,AttributeError,TypeError,subprocess.TimeoutExpired) as e:
        d=dict(status='hold',reason=str(e) if isinstance(e,ValueError) else type(e).__name__)
    print(json.dumps(d,sort_keys=True))
    return 75 if d['status'].startswith('hold') else 0
if __name__=='__main__':raise SystemExit(main())
PY
dest=$r/ops/nox_storage_ops.py
if [ -e "$dest" ] || [ -L "$dest" ]; then
  test -f "$dest" && test ! -L "$dest" && cmp -s "$t/ops.py" "$dest" || exit 78
else
  install -m 700 "$t/ops.py" "$dest"
fi
now=$(date -u +%s)
ck=0
if [ "$now" -lt 1796430900 ]; then
  timeout 650s nice -n 10 python3 -I -B "$dest" evict-verified-cold >"$t/report.json" || ck=$?
else
  printf '%s\n' '{"status":"hold","reason":"cleanup_window_expired"}' >"$t/report.json"
  ck=75
fi
if [ ! -s "$t/report.json" ]; then
  printf '%s\n' '{"status":"hold","reason":"cleanup_incomplete_see_local_audit"}' >"$t/report.json"
  ck=75
fi
result=$(mktemp "$r/control_reports/.weight-housekeeping.XXXXXXXX")
cat "$t/report.json" >"$result"
mv -fT -- "$result" "$r/control_reports/NOX-K1-cleanup-verified.json"
cat "$t/report.json"
exit "$ck"
