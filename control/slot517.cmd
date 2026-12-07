#!/usr/bin/env bash
# NOX K1: print/code and install continuous *real source* card generator.
# Uses only existing canonical repo and one queue; never issues native TaskID.
# No fake READY, no STOP/S03/CAS/COMBANK bypass, no model duplication, no CI.
set -Eeuo pipefail
umask 077
export GIT_TERMINAL_PROMPT=0
R=/workspace/nox
REPO="$R/control_repo"
OPS="$R/ops"
CR="$R/control_reports"
ST="$R/state"
PATH_SOURCE="deploy/nox_global_ops_24x7.py"
SOURCE="$REPO/$PATH_SOURCE"
TARGET="$OPS/nox_global_ops_24x7.py"
PIN=bf5bf3c720f91aa602e8a5b49bbd9d8cf08566a6
REPORT="$CR/nox_global_ops_517.json"
STATUS=HOLD_INITIAL
REASON=UNKNOWN
STAGED=0
SERVICE=NOT_CHECKED
receipt() {
  python3 - "$REPORT" "$STATUS" "$REASON" "$STAGED" "$SERVICE" <<'PY' || true
import datetime,json,os,sys,tempfile
p,state,reason,staged,service=sys.argv[1:]
data={"schema":"nox.k1.global-24x7.install.v12",
 "observed_at_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
 "state":state,"reason":reason,
 "source_git_blob":"bf5bf3c720f91aa602e8a5b49bbd9d8cf08566a6",
 "source_staged":staged=="1","supervisor":service,
 "real_canonical_source":"deploy/canon_tasks/tasks.jsonl",
 "card_storage":"state/nox_global_card_proposals",
 "new_execution_queue_created":False,"auto_slots_configured":15,
 "native_15_running":"UNVERIFIED","taskpacket_step0_accepted":"UNVERIFIED",
 "s03_owner_bridge":"UNVERIFIED","combank_accepted":"UNVERIFIED",
 "model_weights_downloaded":0,"model_weights_copied":0,
 "tests_run_by_this_installer":0}
os.makedirs(os.path.dirname(p),exist_ok=True)
fd,tmp=tempfile.mkstemp(prefix=".nox-global-517-",dir=os.path.dirname(p))
try:
 with os.fdopen(fd,"w") as f:
  json.dump(data,f,ensure_ascii=False,sort_keys=True)
  f.write("\n");f.flush();os.fsync(f.fileno())
 os.chmod(tmp,0o600);os.replace(tmp,p)
finally:
 if os.path.exists(tmp):os.unlink(tmp)
print("NOX517_RECEIPT="+json.dumps(data,ensure_ascii=False,sort_keys=True))
PY
}
trap receipt EXIT
hold(){ STATUS=HOLD;REASON="$1";exit 75; }
for tool in git python3 timeout flock supervisorctl install;do
 command -v "$tool" >/dev/null 2>&1 || hold "MISSING_$tool"
done
test -d "$CR" && test -d "$ST" && test -d "$OPS" && test -d "$REPO/.git" || hold NOX_K1_STRUCTURE_NOT_READY
test -f "$SOURCE" && test ! -L "$SOURCE" || hold SOURCE_NOT_REGULAR
test "$(git -C "$REPO" hash-object --no-filters "$SOURCE")" = "$PIN" || hold TRACKED_SOURCE_SHA_DRIFT
test "$(git -C "$REPO" rev-parse --verify "HEAD:$PATH_SOURCE")" = "$PIN" || hold TRACKED_COMMIT_SHA_DRIFT
# Real task corpus + policy must both be committed, not transient/written by another process.
for f in deploy/canon_tasks/tasks.jsonl deploy/nox_v12_global_policy.json;do
 test -f "$REPO/$f" && test ! -L "$REPO/$f" || hold CANON_OR_POLICY_NOT_REGULAR
 current="$(git -C "$REPO" hash-object --no-filters "$REPO/$f" 2>/dev/null || true)"
 committed="$(git -C "$REPO" rev-parse --verify "HEAD:$f" 2>/dev/null || true)"
 test -n "$current" && test "$current" = "$committed" || hold CANON_OR_POLICY_SHA_DRIFT
done
exec 8>"$ST/nox_global_install_517.lock"
flock -n 8 || hold CONCURRENT_GLOBAL_INSTALLER

test ! -L "$TARGET" || hold INSTALLED_OBSERVER_SYMLINK
if test -f "$TARGET";then
 test "$(git hash-object --no-filters "$TARGET")" = "$PIN" || hold INSTALLED_SOURCE_CHANGED
else
 temp="$(mktemp "$OPS/.nox-global517.XXXXXXXX")" || hold INSTALL_TMP_FAIL
 install -m 0600 "$SOURCE" "$temp" || hold INSTALL_COPY_FAIL
 mv -f "$temp" "$TARGET" || hold INSTALL_ATOMIC_FAIL
fi
test "$(git hash-object --no-filters "$TARGET")" = "$PIN" || hold INSTALLED_DIGEST_FAIL
STAGED=1
# One actual source pass: read real TaskIDs and materialize first <=12 real
# SOURCE-GROUNDED cards. This is not a fake test or native job acceptance.
rc=0
timeout -k 3s 45s python3 -B "$TARGET" --root "$R" --once \
  >"$CR/nox_global_517_first_real_cards.txt" 2>&1 || rc=$?
test "$rc" = 0 || hold REAL_CANON_CARD_MATERIALIZATION_FAILED
test -s "$CR/nox_global_ops_v12_runtime.json" || hold GLOBAL_RUNTIME_REPORT_MISSING

# Lightweight observation service persists independently of user turns. It is
# not a second scheduler: no native worker starts, model calls or queue writes.
CONF=/etc/supervisor/conf.d/nox_global_ops_v12.conf
test -d /etc/supervisor/conf.d && test ! -L "$CONF" || hold SUPERVISOR_CONFIG_PATH_UNAVAILABLE
PYTHON="$(command -v python3)"
cat > "$ST/nox_global_ops_517_desired.conf" <<END
[program:nox_global_ops_v12]
command=$PYTHON -B $TARGET --root $R --serve --interval 90
directory=$R
environment=NOX_ROOT="$R"
autostart=true
autorestart=true
startretries=5
stdout_logfile=$R/logs/nox_global_ops_v12.log
redirect_stderr=true
stopsignal=TERM
stopwaitsecs=10
END
if test -f "$CONF";then
 cmp -s "$CONF" "$ST/nox_global_ops_517_desired.conf" || hold SUPERVISOR_CONFIG_CHANGED
else
 install -m 0600 "$ST/nox_global_ops_517_desired.conf" "$CONF" || hold SUPERVISOR_INSTALL_FAIL
fi
mkdir -p "$R/logs"
timeout -k 3s 18s supervisorctl reread >/dev/null 2>&1 || hold SUPERVISOR_REREAD_FAILED
timeout -k 3s 25s supervisorctl update >/dev/null 2>&1 || hold SUPERVISOR_UPDATE_FAILED
SERVICE="$(timeout -k 2s 10s supervisorctl status nox_global_ops_v12 2>&1 || true)"
echo "NOX517_SUPERVISOR=$SERVICE"
case "$SERVICE" in
 *RUNNING*) STATUS=GLOBAL_CARDFORGE_PROCESS_RUNNING;REASON=WAITING_NATIVE_S03_OWNER_STEP0_COMBANK ;;
 *) STATUS=HOLD;REASON=SUPERVISOR_NOT_RUNNING;exit 75 ;;
esac
