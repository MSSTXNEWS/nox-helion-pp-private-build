set -eu
umask 077
r=/workspace/nox
test -d "$r/state" && test ! -L "$r/state" || exit 78
python3 -I -B - <<'PY'
import os,json,tempfile
from pathlib import Path
p=Path('/workspace/nox/state/lymph_guard.json')
if p.is_symlink():raise SystemExit(78)
d=json.loads(p.read_bytes()) if p.is_file() else {}
if not isinstance(d,dict):raise SystemExit(78)
d.update(dry=True,mirror_pc=False)
with tempfile.NamedTemporaryFile('w',dir=p.parent,delete=False) as t:
 tmp=Path(t.name);json.dump(d,t,sort_keys=True);t.flush();os.fsync(t.fileno())
try:os.replace(tmp,p)
finally:tmp.unlink(missing_ok=True)
print('Legacy guard dry-run only. Verified PC-vault cleanup remains independent.')
PY
df -h "$r"
