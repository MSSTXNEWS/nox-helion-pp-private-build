set -euo pipefail
umask 077
r=/workspace/nox
stage=$r/staging
repo=$r/control_repo
revision=171ee6a6cde34e59e0f530672419dda7ae588f91
receipt_name=NOX-K1-exec3-${revision:0:12}-v2-receipt.json
dest=$stage/exec3-integrated-v2-${revision:0:12}
test "$(date -u +%s)" -lt 1796428620 || exit 75
test ! -L "$stage" && mkdir -p "$stage"
t=$(mktemp -d "$stage/.exec3-adhoc-XXXXXXXX")
trap 'rm -rf -- "$t"' EXIT
runner=$(command -v python3)
export GIT_CEILING_DIRECTORIES="$stage"
export LC_ALL=C.UTF-8
mkdir "$t/home" "$t/tmp" "$t/repo"
isolated=(env -i "PATH=$PATH" "HOME=$t/home" "TMPDIR=$t/tmp" LC_ALL=C.UTF-8 "GIT_CEILING_DIRECTORIES=$stage" "$runner" -I -B)
if [ -e "$dest" ] || [ -L "$dest" ]; then
  test -d "$dest" && test ! -L "$dest" && test -f "$dest/receipt.json" || exit 79
  (cd "$dest" && sha256sum --strict -c --quiet SHA256SUMS)
  "${isolated[@]}" -c 'import json,sys;r=json.load(open(sys.argv[1]));assert r["commit"]==sys.argv[2] and r["status"]=="staged"' "$dest/receipt.json" "$revision"
else
  test "$(df --output=avail -B1 "$stage" | tail -1)" -ge 134217728 || { echo HOLD_low_disk; exit 75; }
  obj="$repo"
  if ! git -C "$obj" cat-file -e "$revision^{commit}" 2>/dev/null; then
    obj="$t/objects"
    git init --bare -q "$obj"
    timeout 35s env GIT_TERMINAL_PROMPT=0 git -C "$obj" -c core.hooksPath=/dev/null fetch --quiet --depth=1 --no-tags https://github.com/MSSTXNEWS/nox-helion-pp-private-build.git "$revision"
    test "$(git -C "$obj" rev-parse FETCH_HEAD)" = "$revision" || exit 78
  fi
  git -C "$obj" archive "$revision" -- deploy/razum deploy/nox_v4 deploy/model_map.json publish control/slot396.cmd | tar -xf - -C "$t/repo"
  src=$t/repo/publish/09-ops/exec3-integrated-ci/run.py
  if ! timeout 160s "${isolated[@]}" "$src" > "$t/suite.log" 2>&1; then
    tail -30 "$t/suite.log"; exit 75
  fi
  tail -6 "$t/suite.log"
  grep -Fxq 'NOX_OFFLINE_INTEGRATION_PASS; K1_NOT_RUN; NO_PRODUCTION_WRITES' "$t/suite.log"
  timeout 90s "${isolated[@]}" - "$t" "$revision" <<'PY'
import datetime, hashlib, importlib.util, json, shutil, sys
from pathlib import Path
w=Path(sys.argv[1]); rev=sys.argv[2]; repo=w/'repo'; pkg=repo/'publish/09-ops'
spec=importlib.util.spec_from_file_location('ci',pkg/'exec3-integrated-ci/run.py')
ci=importlib.util.module_from_spec(spec); spec.loader.exec_module(ci)
ci.exact_process(repo,w/'api')
ci.team_and_combank(repo,w/'team')
out=w/'release'; runtime=out/'deploy/razum'; v4=out/'deploy/nox_v4'
shutil.copytree(w/'api/src',runtime)
shutil.copytree(repo/'deploy/nox_v4',v4)
shutil.copyfile(repo/'deploy/model_map.json',out/'deploy/model_map.json')
for name in ('selfwork.py','self_reflect.py','nox_combank_state.py'):
    part='selfwork' if name=='selfwork.py' else 'combank'
    shutil.copyfile(w/'team'/part/'deploy/razum'/name,runtime/name)
shutil.copyfile(w/'team/combank/deploy/nox_v4/capability.py',v4/'capability.py')
for base, name in (('exec3-team','nox_task_team.py'),('nox-fast90/runtime','nox_fast_runtime.py'),('nox-fast90/limit','capacity_limit.py')):
    shutil.copyfile(pkg/base/name,runtime/name)
shutil.copytree(repo/'publish',out/'publish')
ci.py(w/'api',str(pkg/'exec3-wave5/full_stack_fixture/exact_runtime_test.py'),str(runtime))
test_code=r"""
import json, sys
from pathlib import Path
rt,v4,state=map(Path,sys.argv[1:])
sys.path[:0]=[str(rt),str(v4)]
import capability, repomap, worktrees, taskpacket, self_reflect, nox_combank_state, nox_fast_runtime, nox_task_team
for mod in (capability,repomap,worktrees,taskpacket):
    assert Path(mod.__file__).resolve().parent==v4.resolve()
assert all(capability.load_catalog()) and capability.build_registry()
self_reflect.to_kombank({'lesson':'isolated fixture'})
assert capability.record_outcome('body','code',task_id='fixture',receipt_id='fixture',ok=True,verified_by='fixture-only')=='recorded'
assert capability.sync_kombank()==1
j=json.loads((state/'kombank.json').read_text())
assert 'само_осознание' in j and 'компетенции_v4' in j
"""
state=w/'fixture-root'/'state'
state.mkdir(parents=True)
ci.py(w/'api',"-c",test_code,str(runtime),str(v4),str(state),env={"NOX_ROOT":str(w/'fixture-root'),"NOX_STATE":str(state)})

for f in (out/'deploy').rglob('*.py'):
    compile(f.read_bytes(),str(f),'exec')
shutil.copyfile(w/'suite.log',out/'checks.txt')
files=sorted(p for p in out.rglob('*') if p.is_file())
if any(p.is_symlink() for p in files): raise ValueError('unexpected symlink')
manifest=''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.relative_to(out).as_posix()+'\n' for p in files)
(out/'SHA256SUMS').write_text(manifest)
receipt={'slot':'slot433','commit':rev,'checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'status':'staged','package_version':2,'checks':'offline suites, merged imports and combined runtime loopback with fixtures',
 'file_count':len(files),'manifest_sha256':hashlib.sha256(manifest.encode()).hexdigest(),
 'production_changed':False,'live_inference':False,'live_queue_changed':False}
(out/'receipt.json').write_text(json.dumps(receipt,sort_keys=True)+'\n')
PY
  test "$(date -u +%s)" -lt 1796428620 || exit 75
  mv -T --no-clobber "$t/release" "$dest"
  test ! -e "$t/release" || exit 79
  (cd "$dest" && sha256sum --strict -c --quiet SHA256SUMS)
fi
cat "$dest/receipt.json"
if command -v rclone >/dev/null 2>&1 && timeout 8s rclone listremotes --long > "$t/remotes.txt" 2>/dev/null; then
  remote=$(awk -v wanted="${GDRIVE_REMOTE:-}" '$1 ~ /^[A-Za-z0-9_][A-Za-z0-9_-]*:$/ && $2=="drive" && (wanted=="" || wanted==$1 || wanted ":"==$1) { count++; name=$1 } END { if (count==1) print name }' "$t/remotes.txt")
  if [ -n "$remote" ]; then
    timeout 18s rclone copyto --immutable --retries 1 --low-level-retries 1 --contimeout 5s --timeout 8s --drive-root-folder-id 1A8z443yyIVPebUT4xyDCyYwsvPp4mldc "$dest/receipt.json" "${remote}$receipt_name" >/dev/null 2>&1 || true
  fi
fi
