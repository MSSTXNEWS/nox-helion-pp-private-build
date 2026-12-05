set -eu
umask 077
r=/workspace/nox
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
cat > "$t/nox_drive_weights.py" <<'PY'
import argparse, datetime, hashlib, json, os, re, shutil, stat, subprocess, tempfile, time
from pathlib import Path
ROOT=Path('/workspace/nox')
FOLDER='1Vohj6L_efTPzyaMhkXjgQo5kvLGhdPqZ'
DIGEST='1288200ae05491b8568c0e6470e0e1df35d84640b1ab83ba5d55c91acf47a5fa'
DEADLINE=1796431500
CHALLENGE='NOX-K1-storage-challenge.json'
RECEIPT='NOX-K1-storage-write-20261204.json'
class Hold(Exception): pass
def rclone_prefix():
    p=ROOT/'bin/rclone'
    c=ROOT/'state/rclone/rclone.conf'
    binary=str(p) if p.is_file() and p.resolve()==p and os.access(p,os.X_OK) else shutil.which('rclone')
    if not binary: raise Hold('rclone_missing')
    if c.is_file():
        st=c.stat()
        if c.resolve()!=c or st.st_mode & 0o077: raise Hold('rclone_config_permissions')
        return [binary,'--config',str(c)]
    return [binary]
def command(args, seconds, stage):
    try:
        p=subprocess.run(args,capture_output=True,timeout=seconds,check=False)
        if p.returncode: raise Hold(stage)
        return p.stdout
    except (OSError, subprocess.TimeoutExpired): raise Hold(stage)
def remote():
    prefix=rclone_prefix()
    want=('gdrive' if '--config' in prefix else os.environ.get('GDRIVE_REMOTE','').rstrip(':'))
    rows=command(prefix+['listremotes','--long'],8,'remote_inventory_failed').decode().splitlines()
    remotes=[a[0] for line in rows if len(a:=line.split())>=2 and a[1]=='drive'
             and re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_-]*:',a[0]) and (not want or a[0]==want+':')]
    if len(remotes)!=1: raise Hold('one_existing_google_remote_required')
    return remotes[0]
def rc(op,*args,seconds=20,stage='drive_operation_failed'):
    return command(rclone_prefix()+[op,*args,'--drive-root-folder-id',FOLDER,'--contimeout','5s','--timeout',
                    '15s','--retries','1','--low-level-retries','1'],seconds,stage)
def free(rem):
    try:
        x=json.loads(rc('about',rem,'--json',stage='quota_probe_failed')).get('free')
        return x if type(x) is int and x>=0 else None
    except (Hold,ValueError,TypeError,AttributeError): return None
def check_challenge(rem):
    body=rc('cat',rem+CHALLENGE,'--count','8192',stage='private_challenge_unreadable')
    if hashlib.sha256(body).hexdigest()!=DIGEST: raise Hold('private_challenge_mismatch')
def probe():
    res=dict(slot='slot437',scope='owner_private_drive',challenge_sha256=DIGEST)
    try:
        if time.time()>DEADLINE: raise Hold('request_expired')
        rem=remote();check_challenge(rem)
        res.update(status='read_verified',remaining_bytes=free(rem))
        with tempfile.TemporaryDirectory() as td:
            out=Path(td)/'receipt.json'
            completed=dict(res,status='roundtrip_verified',checked_at=datetime.datetime.now(datetime.timezone.utc).isoformat())
            payload=json.dumps(completed,sort_keys=True).encode()+b'\n'
            out.write_bytes(payload)
            rc('copyto','--immutable',str(out),rem+RECEIPT,stage='private_receipt_write_failed')
            if rc('cat',rem+RECEIPT,'--count','8192',stage='private_receipt_readback_failed')!=payload:
                raise Hold('private_receipt_readback_mismatch')
            return completed
    except Hold as e:
        res.update(status='hold',reason=str(e),checked_at=datetime.datetime.now(datetime.timezone.utc).isoformat())
        return res
def backup(path,sha):
    base=(ROOT/'models').resolve()
    src=Path(path)
    if base!=ROOT/'models' or not src.is_absolute() or src.resolve()!=src or base not in src.parents:
        raise Hold('source_must_be_a_regular_file_inside_models')
    if src.suffix.lower() not in ('.gguf','.safetensors','.onnx','.pt','.pth','.ckpt') or not re.fullmatch(r'[A-Za-z0-9_.-]{1,130}',src.name):
        raise Hold('weight_filename_not_allowed')
    st=src.stat()
    if not stat.S_ISREG(st.st_mode) or st.st_size<=0: raise Hold('invalid_weight_source')
    rem=remote();check_challenge(rem)
    quota=free(rem)
    if quota is None or quota<st.st_size+64*1024*1024: raise Hold('insufficient_or_unknown_drive_quota')
    h=hashlib.sha256();md=hashlib.md5(usedforsecurity=False)
    with src.open('rb') as f:
        for chunk in iter(lambda:f.read(4*1024*1024),b''):
            h.update(chunk);md.update(chunk)
    def same():
        s=src.stat()
        return (s.st_ino,s.st_dev,s.st_size,s.st_mtime_ns)==(st.st_ino,st.st_dev,st.st_size,st.st_mtime_ns) and src.resolve()==src
    if not same() or h.hexdigest()!=sha: raise Hold('source_changed_or_sha256_mismatch')
    target='weights/'+sha+'/'+src.name
    rc('copyto','--immutable','--checksum',str(src),rem+target,seconds=24*3600,stage='weight_copy_failed')
    checks=rc('md5sum',rem+target,stage='drive_checksum_unavailable').decode().strip().split()
    if not same() or not checks or checks[0].lower()!=md.hexdigest(): raise Hold('weight_verify_failed')
    return dict(status='weight_copy_verified',bytes=st.st_size,source_sha256=sha,remote_md5=checks[0],name=src.name)
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--probe',action='store_true')
    p.add_argument('--copy-weight')
    p.add_argument('--expect-sha256')
    a=p.parse_args()
    if a.probe and not a.copy_weight and not a.expect_sha256: res=probe()
    elif a.copy_weight and re.fullmatch(r'[0-9a-f]{64}',a.expect_sha256 or '') and not a.probe:
        try: res=backup(a.copy_weight,a.expect_sha256)
        except (Hold,OSError) as e: res=dict(status='hold',reason=str(e) if isinstance(e,Hold) else 'weight_source_error')
    else: p.error('provide --probe, or explicit --copy-weight and --expect-sha256')
    print(json.dumps(res,sort_keys=True))
    return 75 if res['status']=='hold' else 0
if __name__=='__main__': raise SystemExit(main())
PY
rc=0
python3 -I -B "$t/nox_drive_weights.py" --probe > "$t/receipt.json" || rc=$?
cat "$t/receipt.json"
if [ "$rc" = 0 ]; then
  test ! -L "$r/ops" || exit 78
  mkdir -p "$r/ops"
  p="$r/ops/nox_drive_weights.py"
  if [ -e "$p" ] || [ -L "$p" ]; then
    test -f "$p" && test ! -L "$p" && cmp -s "$t/nox_drive_weights.py" "$p" || exit 78
  else
    tmp_helper=$(mktemp "$r/ops/.nox_drive_weights.XXXXXXXX")
    cat "$t/nox_drive_weights.py" > "$tmp_helper"
    ln -- "$tmp_helper" "$p" || { rm -f -- "$tmp_helper"; exit 78; }
    rm -f -- "$tmp_helper"
  fi
fi
if [ -d "$r/control_reports" ] && [ ! -L "$r/control_reports" ] && [ -s "$t/receipt.json" ]; then
  p=$(mktemp "$r/control_reports/.storage-drive.XXXXXXXX")
  cat "$t/receipt.json" > "$p"
  mv -fT -- "$p" "$r/control_reports/slot437-storage-drive.txt"
fi
exit "$rc"
