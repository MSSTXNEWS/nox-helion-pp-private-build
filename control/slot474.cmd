set -eu
umask 077
r=/workspace/nox
src=$r/control_repo/publish/09-ops/dispatch-20261205/public-routing.json
test -f "$src" && test ! -L "$src" || exit 78
printf '%s  %s\n' 'dadc2633dab276ea35bdba37f9820152a27925820d21e987dacb7cac19e598b1' "$src" | sha256sum --strict -c --quiet
python3 -I -B - "$src" <<'PY'
import datetime,json,os,shutil,sys,tempfile
from pathlib import Path
src=Path(sys.argv[1]);r=Path('/workspace/nox')
x=json.loads(src.read_bytes())
ids=[a for b in x['lanes'].values() for a in b]
if x['schema']!='NOX_ROUTING_V1' or x['mode']!='review_only' or len(ids)!=len(set(ids)) or len(ids)!=2668:raise SystemExit(78)
if (r/'staging').is_symlink() or (r/'control_reports').is_symlink():raise SystemExit(78)
dest=r/'staging/nox-dispatch-review-20261205'
dest.mkdir(mode=0o700,parents=True,exist_ok=True)
if dest.resolve()!=dest:raise SystemExit(78)
def write(p,b):
    with tempfile.NamedTemporaryFile('wb',dir=p.parent,delete=False) as t:
        tmp=Path(t.name);t.write(b);t.flush();os.fsync(t.fileno())
    try:os.replace(tmp,p)
    finally:tmp.unlink(missing_ok=True)
write(dest/'public-routing.json',src.read_bytes())
u=shutil.disk_usage(r)
report={'status':'staged_review_only','checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'routes':len(ids),'disk_free_bytes':u.free,'active_workers_started':False,'private_drive_tasks_imported':False,
 'weights_deleted':False,'priority':['fresh_report','safe_disk_space','verified_pc_transfer']}
write(r/'control_reports/NOX-DISPATCH-20261205.txt',json.dumps(report,sort_keys=True).encode()+b'\n')
print(json.dumps(report,sort_keys=True))
PY
