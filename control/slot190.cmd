set -eu
umask 077
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
rc=0
python3 -I - > "$t/receipt.json" <<'PY' || rc=$?
import datetime, hashlib, json, os, re, shutil, stat, sys, tempfile, time
from pathlib import Path
root = Path('/workspace/nox')
name = 'gpt-oss-120b'
rel = 'models/big/council/gpt-oss-120b'
filename = 'gpt-oss-120b-MXFP4.gguf'
out = {'slot':'slot190','model':name}
def finish(state, **kw):
    out.update(status=state, checked_at=datetime.datetime.now(datetime.timezone.utc).isoformat(), **kw)
    print(json.dumps(out, sort_keys=True), flush=True)
    sys.exit(0 if state in ('deleted','already_absent') else 75)
def busy(st):
    key = st.st_ino
    device = st.st_dev
    for p in Path('/proc').iterdir():
        if not p.name.isdigit(): continue
        try:
            with (p/'maps').open(errors='replace') as maps:
                for line in maps:
                    fields = line.split(None, 5)
                    if len(fields) >= 5 and fields[4] == str(key):
                        a,b = (int(s,16) for s in fields[3].split(':'))
                        if (a,b) == (os.major(device),os.minor(device)): return True
            for fd in (p/'fd').iterdir():
                try: fs = fd.stat()
                except FileNotFoundError: continue
                if (fs.st_dev,fs.st_ino) == (device,key): return True
        except (FileNotFoundError, ProcessLookupError): continue
        except PermissionError: raise RuntimeError('open_file_scan_incomplete')
    return False
def main():
    if time.time() >= 1796427840: finish('hold', reason='request_expired')
    d = root/rel
    target = d/filename
    if d.resolve() != d or target.resolve() != target: finish('hold',reason='symlink')
    if not d.is_dir():
        if d.parent.is_dir() and not d.exists(): finish('already_absent',free_bytes=shutil.disk_usage(d.parent).free)
        finish('hold',reason='catalog_directory_missing')
    before = shutil.disk_usage(d).free
    try: st = target.lstat()
    except FileNotFoundError: finish('already_absent', free_bytes=before)
    if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1 or st.st_dev != d.stat().st_dev:
        finish('hold',reason='not_unshared_local_weight')
    if busy(st): finish('hold',reason='weight_in_use')
    with target.open('rb') as f:
        if (os.fstat(f.fileno()).st_dev,os.fstat(f.fileno()).st_ino) != (st.st_dev,st.st_ino): finish('hold',reason='file_changed')
        h=hashlib.sha256()
        for chunk in iter(lambda: f.read(8*1024*1024),b''):
            if time.time() >= 1796427840: finish('hold',reason='request_expired')
            h.update(chunk)
        digest=h.hexdigest()
    def unchanged(p):
        s=p.lstat()
        return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_nlink)==(st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,1)
    if time.time() >= 1796427840: finish('hold',reason='request_expired')
    if not unchanged(target) or busy(st): finish('hold',reason='weight_changed_or_in_use')
    vac=root/'state'/'vacated'
    if vac.resolve()!=vac: finish('hold',reason='state_symlink')
    vac.mkdir(exist_ok=True)
    marker=vac/(name+'.manifest.json')
    if marker.is_symlink(): finish('hold',reason='manifest_symlink')
    if not marker.exists():
        man=dict(name=name,repo='ggml-org/gpt-oss-120b-GGUF',path=rel,include=filename,
                 reason='owner approved exact weight removal',size=st.st_size,
                 files=[dict(rel=filename,size=st.st_size,sha256=digest)])
        with tempfile.NamedTemporaryFile(mode='w',dir=vac,delete=False) as f:
            tmp=Path(f.name)
            json.dump(man,f); f.flush(); os.fsync(f.fileno())
        try: os.link(tmp,marker)
        finally: tmp.unlink()
    m=json.loads(marker.read_text())
    if m.get('name')!=name or m.get('path')!=rel or not any(x.get('rel')==filename and x.get('sha256')==digest for x in m.get('files',[])):
        finish('hold',reason='manifest_mismatch')
    td=Path(tempfile.mkdtemp(prefix='.nox-vacate-',dir=d))
    try:
        staged=td/filename
        target.rename(staged)
        try:
            if not unchanged(staged) or busy(st) or target.exists():
                raise RuntimeError('weight_changed_or_in_use')
            staged.unlink()
        finally:
            if staged.exists():
                if target.exists():
                    raise RuntimeError('unexpected_recreation')
                staged.rename(target)
    finally:
        if not any(td.iterdir()): td.rmdir()
    after=shutil.disk_usage(d).free
    finish('deleted', file_bytes=st.st_size, allocated_bytes=st.st_blocks*512,
           free_before_bytes=before,free_after_bytes=after,free_delta_bytes=after-before)
try: main()
except Exception as e: finish('hold',reason=str(e) if isinstance(e,RuntimeError) else type(e).__name__)
PY
cat "$t/receipt.json"
if command -v rclone >/dev/null 2>&1 && timeout 8s rclone listremotes --long > "$t/remotes.txt" 2>/dev/null; then
  remote=$(awk -v wanted="${GDRIVE_REMOTE:-}" '$1 ~ /^[A-Za-z0-9_][A-Za-z0-9_-]*:$/ && $2=="drive" && (wanted=="" || wanted==$1 || wanted ":"==$1) { count++; name=$1 } END { if (count==1) print name }' "$t/remotes.txt")
  if [ -n "$remote" ] && [ -s "$t/receipt.json" ]; then
    timeout 18s rclone copyto --immutable --retries 1 --low-level-retries 1 --contimeout 5s --timeout 8s --drive-root-folder-id 1A8z443yyIVPebUT4xyDCyYwsvPp4mldc "$t/receipt.json" "${remote}NOX-K1-slot190-oss120b-receipt.json" >/dev/null 2>&1 || true
  fi
fi
exit "$rc"
