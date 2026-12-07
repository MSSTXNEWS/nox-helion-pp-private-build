#!/usr/bin/env bash
# NOX K1 15 AUTO real-owner admission: safe bootstrap through existing poller.
# ONE canonical queue. No bypass of STOP, principal rights, CAS, S03, COMBANK.
# No fabricated TaskIDs, worker PIDs, resource counters or accepted receipts.
set -Eeuo pipefail
export GIT_TERMINAL_PROMPT=0
umask 077
ROOT=/workspace/nox
BRANCH=nox-v12-compute90-20261207
PIN=2eeba8d5dc823a3c75f70b8b6eb4417b2e314779
GITLAB=https://gitlab.com/s-grouptwet/nox-helion-pp-private-build.git
CHECKOUT="$ROOT/state/nox_auto15_gitlab_512"
TARGET="$ROOT/ops/nox_v12_15_owner_bridge.py"
BROKER_STAGE="$ROOT/ops/nox_compute90"
BROKER_TARGET="$BROKER_STAGE/nox_resource_broker_v12.py"
REPORT="$ROOT/control_reports/nox_auto15_activation_512.json"
mkdir -p "$ROOT/control_reports" "$ROOT/state" || exit 75
status=HOLD_INITIAL
reason=UNKNOWN
active=0
source_installed=false
owner_integration=false
selftest=false
now(){ date -u +%FT%TZ; }
finish(){
  python3 - "$REPORT" "$status" "$reason" "$active" "$source_installed" "$owner_integration" "$selftest" <<'PY' || true
import datetime,json,os,sys,tempfile
path,state,why,count,installed,bound,test=sys.argv[1:]
out={
 "schema":"nox.k1.auto15-control-receipt.v1",
 "observed_at_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
 "status":state,"reason":why,"target_auto":15,
 "native_auto_verified":int(count),
 "source_installed":installed=="true","owner_integration":bound=="true",
 "synthetic_selftest_passed":test=="true",
 "combank_accepted_verified":False,
 "preserves_existing_queue":True,
 "protects_stop_s03_owner_cas_combank":True,
 "source_commit":"2eeba8d5dc823a3c75f70b8b6eb4417b2e314779",
 "compute_targets":{"cpu_pct":90.0,"gpu_pct":90.0},
 "advisory_only":true,"live_90pct_governor_confirmed":false}
os.makedirs(os.path.dirname(path),exist_ok=True)
fd,tmp=tempfile.mkstemp(prefix=".nox15-",dir=os.path.dirname(path))
try:
 with os.fdopen(fd,"w") as file:
  json.dump(out,file,ensure_ascii=False,sort_keys=True)
  file.flush()
  os.fsync(file.fileno())
 os.chmod(tmp,0o600)
 os.replace(tmp,path)
finally:
 if os.path.exists(tmp):os.unlink(tmp)
print("NOX15_K1_RECEIPT="+json.dumps({k:out[k] for k in
("observed_at_utc","status","reason","target_auto","native_auto_verified",
"source_installed","owner_integration","synthetic_selftest_passed")},ensure_ascii=False))
PY
}
trap finish EXIT
hold(){ status="HOLD";reason="$1";exit 75; }
command -v python3 >/dev/null 2>&1 || { status=HOLD;reason=PYTHON_MISSING;exit 75; }
command -v timeout >/dev/null 2>&1 || hold TIMEOUT_MISSING
command -v git >/dev/null 2>&1 || hold GIT_MISSING
test -d "$ROOT/ops" || hold NOX_OPS_NOT_MOUNTED
command -v flock >/dev/null 2>&1 || hold FLOCK_MISSING
exec 8>"$ROOT/state/nox_auto15_512.lock"
flock -n 8 || hold ALREADY_RUNNING
# Code-only staging is allowed under resource pressure; resource pressure still
# blocks real claims, model installs and any bulk download.
DISK_MIB="$(python3 - "$ROOT" <<'PY'
import os,sys
fs=os.statvfs(sys.argv[1])
print(fs.f_bavail*fs.f_frsize//(1024*1024))
PY
)" || hold CANNOT_READ_DISK
test "$DISK_MIB" -ge 400 || hold TOO_LITTLE_DISK_EVEN_FOR_SOURCE
REMOTE="$(timeout 35 git -c credential.interactive=never ls-remote "$GITLAB" "refs/heads/$BRANCH" 2>/dev/null | cut -f1)" || hold GITLAB_AUTH_OR_NETWORK
test "$REMOTE" = "$PIN" || hold PIN_CHANGED_OR_NOT_FOUND
test ! -L "$CHECKOUT" || hold CHECKOUT_SYMLINK
if test ! -d "$CHECKOUT/.git"; then
  mkdir -p "$CHECKOUT"
  git -C "$CHECKOUT" init -q || hold CHECKOUT_INIT
  git -C "$CHECKOUT" remote add origin "$GITLAB" || hold CHECKOUT_ORIGIN
  git -C "$CHECKOUT" config core.sparseCheckout true
  printf '/proprietary/nox_v12_15_owner_bridge.py\n/proprietary/nox_resource_broker_v12.py\n' >"$CHECKOUT/.git/info/sparse-checkout"
else
  test "$(git -C "$CHECKOUT" remote get-url origin)" = "$GITLAB" || hold CHECKOUT_ORIGIN_CHANGED
  test -z "$(git -C "$CHECKOUT" status --porcelain)" || hold CHECKOUT_DIRTY
fi
# Existing sparse checkouts must also include the resource broker.
printf '/proprietary/nox_v12_15_owner_bridge.py\n/proprietary/nox_resource_broker_v12.py\n' >"$CHECKOUT/.git/info/sparse-checkout"
timeout 100 git -C "$CHECKOUT" -c credential.interactive=never fetch -q --depth 1 --filter=blob:none origin "refs/heads/$BRANCH" 2>/dev/null || hold GITLAB_FETCH
git -C "$CHECKOUT" checkout -q -B "$BRANCH" FETCH_HEAD || hold CHECKOUT_UPDATE
test "$(git -C "$CHECKOUT" rev-parse HEAD)" = "$PIN" || hold COMMIT_NOT_PINNED
MODULE="$CHECKOUT/proprietary/nox_v12_15_owner_bridge.py"
test -f "$MODULE" && test ! -L "$MODULE" || hold PRIVATE_MODULE_MISSING
python3 -B "$MODULE" > "$ROOT/state/nox_auto15_512_selftest.json" || hold OWNER_BRIDGE_SELFTEST_FAILED
# The paired resource broker must pass its own synthetic checks before staging.
BROKER="$CHECKOUT/proprietary/nox_resource_broker_v12.py"
test -f "$BROKER" && test ! -L "$BROKER" || hold BROKER_90_SOURCE_MISSING
timeout 18 python3 -B "$BROKER" --selftest >"$ROOT/state/nox_compute90_512_broker_selftest.json" || hold BROKER_90_SELFTEST_FAILED
mkdir -p "$BROKER_STAGE" || hold BROKER_STAGE_DIR
if test -L "$BROKER_STAGE" || test -L "$BROKER_TARGET"; then hold BROKER_STAGE_SYMLINK;fi
BROKER_TMP="$(mktemp "$BROKER_STAGE/.nox90_512.XXXXXXXX")" || hold BROKER_STAGE_TMP
install -m 0600 "$BROKER" "$BROKER_TMP" || hold BROKER_STAGE_COPY
mv -f "$BROKER_TMP" "$BROKER_TARGET" || hold BROKER_STAGE_PUBLISH
selftest=true
TMP="$(mktemp "$ROOT/ops/.nox15_512.XXXXXXXX")" || hold STAGING_TMP_FAILED
trap 'rm -f "$TMP" 2>/dev/null || true; finish' EXIT
install -m 0600 "$MODULE" "$TMP" || hold COPY_FAILED
python3 -m py_compile "$TMP" >/dev/null 2>&1 || {
  # .py_compile on a non-.py temporary suffix can still work; run compile() below
  python3 - "$TMP" <<'PY' || exit 75
import pathlib,sys
compile(pathlib.Path(sys.argv[1]).read_bytes(),sys.argv[1],"exec")
PY
}
mv -f "$TMP" "$TARGET" || hold PUBLISH_FAILED
source_installed=true
# Existing capacity probe is read-only. Missing probe must not block source sync.
if test -f "$ROOT/ops/nox_v12_15_capacity_preflight.py"; then
 timeout 18 python3 -B "$ROOT/ops/nox_v12_15_capacity_preflight.py" \
  >"$ROOT/control_reports/nox_auto15_512_preflight_stdout.txt" 2>&1 || true
fi
# Runtime integration must occur INSIDE the canonical owner/dispatcher call site.
# We will not load an unidentified Python module or manufacture a second scheduler.
# A prepared owner bridge is not a native running agent.
status=SOURCE_STAGED
reason=OWNER_NATIVE_ADAPTER_NOT_VERIFIED
echo NOX15_K1_SOURCE_COMMIT="$PIN"
echo NOX15_K1_SOURCE_STAGED="$TARGET"
echo NOX15_K1_COMPUTE90_BROKER_STAGED="$BROKER_TARGET"
echo NOX15_K1_CPU_GPU_TARGETS="90/90"
echo NOX15_K1_EXISTING_QUEUE=UNCHANGED
echo NOX15_K1_STOP_PROTECTED=TRUE
echo NOX15_K1_NATIVE_EXECUTORS=NOT_CLAIMED_BY_BOOTSTRAP
