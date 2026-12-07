#!/usr/bin/env bash
# NOX K1 519: THREE independent tiny CPU supervisory models A/B/C.
# Quorum 2/3, peer recovery fallback, pinned sources, bounded Supervisor start.
# Does NOT replace incumbent owner/S03/COMBANK, issue tasks or copy LLM weights.
set -Eeuo pipefail
umask 077
export GIT_TERMINAL_PROMPT=0
R=/workspace/nox
REPO="$R/control_repo"
OPS="$R/ops"
ST="$R/state"
CR="$R/control_reports"
SRC=deploy/nox_autonomic_micro_v12.py
SRC_PIN=b266642e725b5f4fd01785139354cb3bade459dd
MANIFEST=deploy/nox_autonomic_full_boot_v12.json
MANIFEST_PIN=36a7ac74648511150fdaaf07ac5c538357bbea4b
INV=deploy/nox_autonomic_model_inventory_v12.py
INV_PIN=8bb4a4794ef4fdd7509e20281b7063bf84c18650
TARGET="$OPS/nox_autonomic_micro_v12.py"
INVENTORY="$OPS/nox_autonomic_model_inventory_v12.py"
REPORT="$CR/nox_autonomic_triple_519.json"
PHASE=PRECHECK
REASON=UNKNOWN
BOOT=UNKNOWN
MISSING=3
receipt() {
 python3 - "$REPORT" "$PHASE" "$REASON" "$BOOT" "$MISSING" <<'PY' || true
import datetime,json,os,sys,tempfile
p,phase,reason,boot,missing=sys.argv[1:]
x={"schema":"nox.k1.autonomic-triple-519.v12",
"observed_at_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
"phase":phase,"reason":reason,"host_bootchain":boot,
"controllers_configured":3,"controllers_not_running":int(missing),
"modules":"A_PROCESS_B_SEMANTIC_C_ARBITER_CPU_RULE_MODELS",
"source_blob":"b266642e725b5f4fd01785139354cb3bade459dd",
"deployment_root":"/workspace/nox","global_queue_mutations":0,
"model_downloads":0,"model_weights_copied":0,"synthetic_tests_run":0,
"native_15_running":"NOT_ATTESTED","combank_accepted":"NOT_ATTESTED",
"supervisor_recoveries_are_not_model_inference":True}
os.makedirs(os.path.dirname(p),exist_ok=True)
fd,tmp=tempfile.mkstemp(prefix=".nox-autonomic519-",dir=os.path.dirname(p))
try:
 with os.fdopen(fd,"w") as file:
  json.dump(x,file,sort_keys=True,ensure_ascii=False)
  file.write("\n");file.flush();os.fsync(file.fileno())
 os.chmod(tmp,0o600);os.replace(tmp,p)
finally:
 if os.path.exists(tmp):os.unlink(tmp)
print("NOX519_RECEIPT="+json.dumps(x,ensure_ascii=False,sort_keys=True))
PY
}
trap receipt EXIT
hold(){ REASON="$1";PHASE=HOLD;exit 75; }
for cmd in git python3 timeout flock install supervisorctl;do
 command -v "$cmd" >/dev/null 2>&1 || hold "MISSING_$cmd"
done
test -d "$CR" && test -d "$ST" && test -d "$OPS" &&
test -d "$REPO/.git" || hold K1_DIRECTORIES_NOT_VERIFIED
test "$(id -u)" -eq 0 || hold SUPERVISOR_INSTALL_REQUIRES_ROOT
exec 8>"$ST/nox_autonomic_install_519.lock"
flock -n 8 || hold CONCURRENT_AUTONOMIC_INSTALL
pin() {
 rel="$1";expected="$2"
 src="$REPO/$rel"
 test -f "$src" && test ! -L "$src" || hold UNTRUSTED_SOURCE_FILE
 current="$(git -C "$REPO" hash-object --no-filters "$src" 2>/dev/null || true)"
 committed="$(git -C "$REPO" rev-parse --verify "HEAD:$rel" 2>/dev/null || true)"
 test "$current" = "$expected" && test "$committed" = "$expected" ||
  hold SOURCE_VERSION_MISMATCH
}
pin "$SRC" "$SRC_PIN"
pin "$MANIFEST" "$MANIFEST_PIN"
pin "$INV" "$INV_PIN"
# Parse source only, not a synthetic acceptance test.
python3 - "$REPO/$SRC" "$REPO/$INV" "$REPO/$MANIFEST" <<'PY' ||
 exit 75
import json,pathlib,sys
for p in sys.argv[1:3]:compile(pathlib.Path(p).read_bytes(),p,"exec")
d=json.loads(pathlib.Path(sys.argv[3]).read_text())
assert d["schema"]=="nox.autonomic.full-boot.v12"
assert len(d["controller_services"])==3
PY
for pair in "$TARGET:$SRC_PIN" "$INVENTORY:$INV_PIN";do
 dest="$(printf '%s' "$pair" | cut -d: -f1)"
 expected="$(printf '%s' "$pair" | cut -d: -f2)"
 if test -L "$dest";then hold TARGET_IS_SYMLINK;fi
 if test -f "$dest";then
  test "$(git hash-object --no-filters "$dest")" = "$expected" ||
   hold UNKNOWN_LIVE_MODULE_VERSION
 fi
done
if test ! -f "$TARGET";then
 tmp="$(mktemp "$OPS/.nox519-core.XXXXXXXX")" || hold SOURCE_TEMP
 install -m 0600 "$REPO/$SRC" "$tmp" && mv -f "$tmp" "$TARGET" ||
 hold SOURCE_COPY_FAILED
fi
if test ! -f "$INVENTORY";then
 tmp="$(mktemp "$OPS/.nox519-inventory.XXXXXXXX")" || hold INVENTORY_TEMP
 install -m 0600 "$REPO/$INV" "$tmp" && mv -f "$tmp" "$INVENTORY" ||
 hold INVENTORY_COPY_FAILED
fi
PHASE=PINNED_SOURCE_INSTALLED

# Actual K1 inventory; reports missing model artifacts without downloading.
timeout -k 2s 25s python3 -B "$INVENTORY" --once --root "$R" \
 >"$CR/nox_models_519_inventory_stdout.txt" 2>&1 ||
 hold K1_REAL_MODEL_INVENTORY_FAILED

# Real host observation for all three microcontrollers (no synthetic tasks).
for role in A B C;do
 timeout -k 2s 28s python3 -B "$TARGET" --role "$role" --once \
  --observe-only --root "$R" \
  >"$CR/nox_autonomic_519_"$role"_first_observation.txt" 2>&1 ||
  hold "K1_ACTUAL_"$role"_OBSERVATION_FAILED"
done
PHASE=TRIPLE_REAL_OBSERVATION_RECORDED

CONF_DIR=/etc/supervisor/conf.d
test -d "$CONF_DIR" || hold SUPERVISOR_CONF_DIRECTORY_MISSING
mkdir -p "$R/logs" "$ST/nox_autonomic"
PYTHON="$(command -v python3)"
for role in A B C;do
 low="$(printf '%s' "$role" | tr '[:upper:]' '[:lower:]')"
 name="nox_autonomic_"$low"_v12"
 conf="$CONF_DIR/$name.conf"
 test ! -L "$conf" || hold SUPERVISOR_CONFIG_SYMLINK
 proposed="$ST/nox_autonomic/$name.desired.conf"
 cat >"$proposed" <<END
[program:$name]
command=$PYTHON -B $TARGET --role $role --serve --root $R --interval 45
directory=$R
autostart=true
autorestart=true
startretries=8
startsecs=2
stopasgroup=false
stopsignal=TERM
stopwaitsecs=10
stdout_logfile=$R/logs/$name.log
stdout_logfile_maxbytes=1MB
stdout_logfile_backups=2
redirect_stderr=true
environment=NOX_ROOT="$R",OMP_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1",MKL_NUM_THREADS="1"
END
 if test -f "$conf";then
  cmp -s "$conf" "$proposed" || hold SUPERVISOR_CONFIG_CONFLICT
 fi
done
for role in A B C;do
 low="$(printf '%s' "$role" | tr '[:upper:]' '[:lower:]')"
 name="nox_autonomic_"$low"_v12"
 conf="$CONF_DIR/$name.conf"
 if test ! -f "$conf";then
  install -m 0600 "$ST/nox_autonomic/$name.desired.conf" "$conf" ||
   hold CONFIG_INSTALL_FAILED
 fi
done
PHASE=THREE_SUPERVISOR_CONFIGS_STAGED
timeout -k 2s 12s supervisorctl reread >/dev/null 2>&1 ||
 hold SUPERVISOR_REREAD_FAILED
for role in A B C;do
 low="$(printf '%s' "$role" | tr '[:upper:]' '[:lower:]')"
 name="nox_autonomic_"$low"_v12"
 timeout -k 2s 20s supervisorctl update "$name" >/dev/null 2>&1 ||
 hold SUPERVISOR_TARGETED_UPDATE_FAILED
done
sleep 3
MISSING=0
for role in A B C;do
 low="$(printf '%s' "$role" | tr '[:upper:]' '[:lower:]')"
 name="nox_autonomic_"$low"_v12"
 status="$(timeout 8 supervisorctl status "$name" 2>&1 || true)"
 echo "NOX519_SERVICE $status"
 case "$status" in *RUNNING*) : ;; *) MISSING=$((MISSING+1)) ;; esac
done
if test "$MISSING" != 0;then hold TRIPLE_SUPERVISOR_NOT_RUNNING;fi

# Host reset requires supervisord itself to be bootstrapped by PID1/init.
# Supervisor autostart does not prove a container restart is recoverable.
pid1="$(cat /proc/1/comm 2>/dev/null || true)"
case "$pid1" in
 supervisord|systemd) BOOT=HOST_INIT_PRESENT_VERIFY_SERVICE_ENABLED ;;
 *) BOOT=HOST_SUPERVISORD_STARTUP_AT_BOOT_NOT_ATTESTED ;;
esac
PHASE=TRIPLE_CPU_CONTROLLERS_RUNNING
REASON=REAL_SEMANTIC_OBSERVATION_STARTED_NATIVE_TASK_ACCEPTANCE_SEPARATE
echo NOX519_CONTROLLERS=3
echo NOX519_DOUBLE_CONTROL=QUORUM_AND_SINGLE_ACTION_LOCK
echo NOX519_NATIVE_15=NOT_ATTESTED
echo "NOX519_BOOT_CHAIN=$BOOT"
