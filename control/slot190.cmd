set -eu
umask 077
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
rc=0
python3 -I - > "$t/receipt.json" <<'PY' || rc=$?
import datetime, hashlib, json, os, select, shutil, signal, stat, sys, tempfile, time
from pathlib import Path
root = Path('/workspace/nox')
name = 'gpt-oss-120b'
rel = 'models/big/council/gpt-oss-120b'
filename = 'gpt-oss-120b-MXFP4.gguf'
out = {'slot':'slot190','model':name,'mode':'stop_then_remove','terminated_processes':0}
def finish(state, **kw):
    out.update(status=state, checked_at=datetime.datetime.now(datetime.timezone.utc).isoformat(), **kw)
    print(json.dumps(out, sort_keys=True), flush=True)
    sys.exit(0 if state in ('deleted','already_absent') else 75)
def references(p, target, st):
    expected = os.fsencode(target)
    raw = (p/'cmdline').read_bytes().split(b'\0')
    args = raw[1:]
    opts = []
    for i, x in enumerate(args):
        if x in (b'-m',b'--model') and i+1 < len(args): opts.append(args[i+1])
        elif x.startswith(b'--model='): opts.append(x.split(b'=',1)[1])
    def same(arg):
        if arg == expected: return True
        if not arg or arg.startswith(b'-'): return False
        path = Path(os.fsdecode(arg))
        if not path.is_absolute(): path = (p/'cwd').resolve(strict=True)/path
        return path.resolve() == target
    exact = any(same(x) for x in opts)
    used = exact
    with (p/'maps').open(errors='replace') as maps:
        for line in maps:
            fields = line.rstrip('\n').split(None,5)
            if len(fields) >= 5 and st and fields[4] == str(st.st_ino):
                a,b = (int(s,16) for s in fields[3].split(':'))
                if (a,b) == (os.major(st.st_dev),os.minor(st.st_dev)): used=True; break
            if len(fields)==6 and fields[5] in (str(target),str(target)+' (deleted)'):
                used=True; break
    if not used:
        for fd in (p/'fd').iterdir():
            try:
                link = os.readlink(fd)
                if link in (str(target),str(target)+' (deleted)'): used=True; break
                if st:
                    fs=fd.stat()
                    if (fs.st_dev,fs.st_ino)==(st.st_dev,st.st_ino): used=True; break
            except FileNotFoundError: continue
    if not used: return False,False
    dedicated = False
    if exact and len(opts)==1:
        exe = Path(os.readlink(p/'exe')).name
        dedicated = exe == 'llama-server' and not any(
            x.split(b'=',1)[0] in (b'--models-dir',b'--models-preset',b'--models-max',
                  b'--hf-repo',b'-hf',b'--model-url',b'--draft-model',b'-md',b'--model-draft')
            or x.lower().endswith(b'.gguf') and not same(x.removeprefix(b'--model=')) for x in args
        )
    return used,dedicated
def holders(target,st):
    found={}
    for p in Path('/proc').iterdir():
        if not p.name.isdigit() or int(p.name)==os.getpid(): continue
        try:
            used,dedicated=references(p,target,st)
            if used: found[int(p.name)]=dedicated
        except (FileNotFoundError,ProcessLookupError): continue
        except PermissionError:
            try: state=(p/'stat').read_text().rsplit(')',1)[1].split()[0]
            except (FileNotFoundError,ProcessLookupError): continue
            if state not in ('Z','X'): raise RuntimeError('open_file_scan_incomplete')
    return found
def stop_dedicated(target,st):
    found=holders(target,st)
    if not found: return
    if not all(found.values()): finish('hold',reason='weight_held_by_unverified_or_shared_process')
    fds=[]
    try:
        # Validate all holders against their stable kernel process handles before signalling any.
        for pid in found:
            try: fd=os.pidfd_open(pid)
            except ProcessLookupError: continue
            try: used,dedicated=references(Path('/proc')/str(pid),target,st)
            except (FileNotFoundError,ProcessLookupError):
                os.close(fd); continue
            except BaseException:
                os.close(fd); raise
            fds.append(fd)
            if not used or not dedicated: finish('hold',reason='process_identity_changed')
        if time.time() >= 1796429100: finish('hold',reason='request_expired')
        poll=select.poll()
        pending=set()
        for fd in fds:
            try:
                signal.pidfd_send_signal(fd,signal.SIGTERM)
                out['terminated_processes']+=1
                poll.register(fd,select.POLLIN)
                pending.add(fd)
            except ProcessLookupError: continue
        deadline=time.monotonic()+15
        while pending and time.monotonic()<deadline:
            ready=poll.poll(max(0,int((deadline-time.monotonic())*1000)))
            if not ready: break
            for fd,_ in ready:
                poll.unregister(fd)
                pending.discard(fd)
        if holders(target,st): finish('hold',reason='process_did_not_exit_or_restarted')
    finally:
        for fd in fds: os.close(fd)
def main():
    if time.time() >= 1796429100: finish('hold', reason='request_expired')
    d = root/rel
    target = d/filename
    if d.resolve() != d or target.resolve() != target: finish('hold',reason='symlink')
    if not d.is_dir():
        if d.parent.is_dir() and not d.exists():
            stop_dedicated(target,None)
            if target.exists(): finish('hold',reason='unexpected_recreation')
            finish('already_absent',free_bytes=shutil.disk_usage(d.parent).free)
        finish('hold',reason='catalog_directory_missing')
    before = shutil.disk_usage(d).free
    try: st = target.lstat()
    except FileNotFoundError:
        stop_dedicated(target,None)
        if target.exists(): finish('hold',reason='unexpected_recreation')
        finish('already_absent',free_bytes=shutil.disk_usage(d).free)
    if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1 or st.st_dev != d.stat().st_dev:
        finish('hold',reason='not_unshared_local_weight')
    if not all(holders(target,st).values()): finish('hold',reason='weight_held_by_unverified_or_shared_process')
    with target.open('rb') as f:
        if (os.fstat(f.fileno()).st_dev,os.fstat(f.fileno()).st_ino) != (st.st_dev,st.st_ino): finish('hold',reason='file_changed')
        h=hashlib.sha256()
        for chunk in iter(lambda: f.read(8*1024*1024),b''):
            if time.time() >= 1796429100: finish('hold',reason='request_expired')
            h.update(chunk)
        digest=h.hexdigest()
    def unchanged(p):
        s=p.lstat()
        return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_nlink)==(st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,1)
    if time.time() >= 1796429100: finish('hold',reason='request_expired')
    if not unchanged(target): finish('hold',reason='weight_changed')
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
    stop_dedicated(target,st)
    if time.time() >= 1796429100: finish('hold',reason='request_expired')
    if not unchanged(target) or holders(target,st): finish('hold',reason='weight_changed_or_in_use')
    td=Path(tempfile.mkdtemp(prefix='.nox-vacate-',dir=d))
    try:
        staged=td/filename
        target.rename(staged)
        try:
            if not unchanged(staged) or holders(target,st) or target.exists():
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
# Durable result for the existing K1-to-PC report mirror, independent of Drive.
reports=/workspace/nox/control_reports
if [ -d "$reports" ] && [ ! -L "$reports" ] && [ -s "$t/receipt.json" ]; then
  result=$(mktemp "$reports/.slot190-result.XXXXXXXX")
  if cat "$t/receipt.json" > "$result" && mv -fT -- "$result" "$reports/slot190-result.txt"; then
    printf '%s\n' 'PC_STORE_REPORT_READY'
  else
    rm -f -- "$result"
    printf '%s\n' 'PC_STORE_REPORT_WRITE_FAILED'
  fi
fi
delivery=drive_not_configured
if command -v rclone >/dev/null 2>&1 && timeout 8s rclone listremotes --long > "$t/remotes.txt" 2>/dev/null; then
  remote=$(awk -v wanted="${GDRIVE_REMOTE:-}" '$1 ~ /^[A-Za-z0-9_][A-Za-z0-9_-]*:$/ && $2=="drive" && (wanted=="" || wanted==$1 || wanted ":"==$1) { count++; name=$1 } END { if (count==1) print name }' "$t/remotes.txt")
  if [ -n "$remote" ] && [ -s "$t/receipt.json" ]; then
    if timeout 18s rclone copyto --immutable --retries 1 --low-level-retries 1 --contimeout 5s --timeout 8s --drive-root-folder-id 1A8z443yyIVPebUT4xyDCyYwsvPp4mldc "$t/receipt.json" "${remote}NOX-K1-slot190-oss120b-retry-receipt.json" >/dev/null 2>&1; then
      delivery=drive_delivered
    else
      delivery=drive_write_failed
    fi
  fi
fi
printf '%s\n' "$delivery"
exit "$rc"
