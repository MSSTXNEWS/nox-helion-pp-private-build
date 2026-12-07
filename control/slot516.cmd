#!/usr/bin/env bash
# NOX K1 15 model-backed logical workers on SAME incumbent selfwork queue.
# Stage only if current public source matches pinned blob. Start only with
# trusted native owner attestation + resource90 + no competing legacy engine.
# No weight duplication/download, no second queue, no fake COMBANK acceptance.
set -Eeuo pipefail
umask 077
export GIT_TERMINAL_PROMPT=0
R=/workspace/nox
REPO="$R/control_repo"
STATE="$R/state"
CR="$R/control_reports"
SOURCE="$REPO/deploy/razum/selfwork.py"
TARGET="$R/razum/selfwork.py"
PIN=c362670159b3fe1071d01fd695624686121450f6
ORIGINAL=35ea8f8df0b4e3e12bdf2cfa2f49d203d192b920
REPORT="$CR/nox_selfwork15_516.json"
STATE_CODE=HOLD_INITIAL
REASON=UNKNOWN
STAGED=0
SUPERVISOR=UNKNOWN
cleanup() {
  python3 - "$REPORT" "$STATE_CODE" "$REASON" "$STAGED" "$SUPERVISOR" <<'PY' || true
import datetime,json,os,sys,tempfile
path,state,reason,staged,supervisor=sys.argv[1:]
x={"schema":"nox.k1.selfwork15.install.v12",
"observed_at_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
"state":state,"reason":reason,"source_sha":"c362670159b3fe1071d01fd695624686121450f6",
"source_staged":staged=="1","supervisor":supervisor,"configured_auto_slots":15,
"real_model_tasks_active":"NOT_ATTESTED","physical_model_generation":"NOT_ATTESTED",
"combank_accepted":"NOT_MEASURED","queue_replaced":False,
"native_owner_cas_claims":"NOT_CLAIMED_BY_SELFWORK",
"gpu_cpu_targets":{"cpu_pct":90.0,"gpu_pct":90.0},
"duplicates_of_model_weights":0}
os.makedirs(os.path.dirname(path),exist_ok=True)
fd,tmp=tempfile.mkstemp(prefix=".nox-sw15-516-",dir=os.path.dirname(path))
try:
 with os.fdopen(fd,"w") as f:
  json.dump(x,f,ensure_ascii=False,sort_keys=True)
  f.write("\n");f.flush();os.fsync(f.fileno())
 os.chmod(tmp,0o600);os.replace(tmp,path)
finally:
 if os.path.exists(tmp):os.unlink(tmp)
print("NOX516_RECEIPT="+json.dumps(x,ensure_ascii=False,sort_keys=True))
PY
}
trap cleanup EXIT
hold(){ STATE_CODE=HOLD;REASON="$1";exit 75; }
test -d "$CR" && test -d "$STATE" && test -d "$REPO/.git" || hold NOX_DIRECTORIES_NOT_READY
for tool in git python3 timeout flock supervisorctl;do
 command -v "$tool" >/dev/null 2>&1 || hold "MISSING_$tool"
done
test -f "$SOURCE" && test ! -L "$SOURCE" || hold TRACKED_SOURCE_MISSING
test "$(git -C "$REPO" hash-object --no-filters "$SOURCE")" = "$PIN" || hold SOURCE_WORKTREE_CHANGED
test "$(git -C "$REPO" rev-parse --verify "HEAD:deploy/razum/selfwork.py")" = "$PIN" || hold SOURCE_COMMIT_CHANGED
exec 8>"$STATE/nox_selfwork15_516.lock"
flock -n 8 || hold STARTER_ALREADY_RUNNING

# Only replace exact known historical source (safe rollback) or equal version.
test -d "$R/razum" && test ! -L "$R/razum" || hold RAZUM_DIRECTORY_NOT_READY
test ! -L "$TARGET" || hold LIVE_SOURCE_SYMLINK
if test -f "$TARGET";then
 CURRENT="$(git hash-object --no-filters "$TARGET" 2>/dev/null || true)"
 case "$CURRENT" in
  "$PIN") : ;;
  "$ORIGINAL")
    mkdir -p "$STATE/selfwork/backup"
    BACKUP="$STATE/selfwork/backup/selfwork.pre516.$ORIGINAL.py"
    if test -f "$BACKUP";then
      cmp -s "$BACKUP" "$TARGET" || hold BACKUP_CONFLICT
    else
      cp -p "$TARGET" "$BACKUP" || hold BACKUP_FAILED
      chmod 600 "$BACKUP"
    fi
    TEMP="$(mktemp "$R/razum/.selfwork516.XXXXXXXX")" || hold INSTALL_TMP_FAILED
    install -m 0600 "$SOURCE" "$TEMP" || hold INSTALL_COPY_FAILED
    mv -f "$TEMP" "$TARGET" || hold INSTALL_ATOMIC_FAILED
    ;;
  *) hold UNRECOGNIZED_LIVE_SELF_WORK_CODE ;;
 esac
else
 TEMP="$(mktemp "$R/razum/.selfwork516.XXXXXXXX")" || hold INSTALL_TMP_FAILED
 install -m 0600 "$SOURCE" "$TEMP" || hold INSTALL_COPY_FAILED
 mv -f "$TEMP" "$TARGET" || hold INSTALL_ATOMIC_FAILED
fi
test "$(git hash-object --no-filters "$TARGET")" = "$PIN" || hold LIVE_INSTALLED_SHA_MISMATCH
python3 - "$TARGET" <<'PY' || hold INSTALLED_SYNTAX_FAILED
from pathlib import Path
import sys
compile(Path(sys.argv[1]).read_bytes(),sys.argv[1],"exec")
PY
STAGED=1
echo NOX516_VERIFIED_SOURCE_INSTALLED_STAGE_ONLY

# Shared GPU admission must exist; no 15 independent GPU copies.
test -f "$REPO/deploy/nox_v4/worktrees.py" || hold SHARED_GPU_ADMISSION_NOT_AVAILABLE
# Native owner/STOP attestation; missing is a HOLD, never fabricate a grant.
NOX_ROOT="$R" NOX_SELFWORK_MULTI15=1 NOX_SELFWORK_V4=1 \
  python3 - "$R" <<'PY' >"$CR/nox_selfwork15_516_preflight.txt" 2>&1 || hold OWNER_OR_RESOURCES_NOT_READY
import hashlib,importlib.util,json,os,stat,sys
from pathlib import Path
root=Path(sys.argv[1])
portfile=root/"ops/nox_native_owner_port_v12.py"
manifest=root/"state/nox_owner_auto15_binding.json"
for f in (portfile,manifest):
 st=f.lstat()
 assert stat.S_ISREG(st.st_mode) and not st.st_mode&0o077 and st.st_uid==os.geteuid(),"UNTRUSTED_OWNER_FILE"
cfg=json.loads(manifest.read_text())
assert cfg.get("schema")=="nox.owner-auto15-binding.v12" and cfg.get("approved") is True,"NO_OWNER_GRANT"
assert cfg.get("owner_port_sha256")==hashlib.sha256(portfile.read_bytes()).hexdigest(),"OWNER_SHA_DRIFT"
spec=importlib.util.spec_from_file_location("nox_approved_owner_port",str(portfile))
assert spec and spec.loader
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
port=mod.create_owner_port()
x=port.read_attested_snapshot()
assert isinstance(x,dict) and x.get("schema")=="nox.owner-auto15.v12","OWNER_SNAPSHOT_UNKNOWN"
for name in ("native_attested","queue_is_incumbent","owner_cas_healthy","stop_healthy","s03_healthy","combank_healthy"):
 assert x.get(name) is True,name
assert x.get("stop_active") is False,"STOP_ACTIVE"
assert x.get("chat_state")=="IDLE" and x.get("chat_idle_stable_pulses",0)>=3,"CHAT_PRIORITY"
assert 0 <= x.get("sample_age_s",999) <= 20,"STALE_OWNER_SNAPSHOT"
sys.path.insert(0,str(root/"razum"))
import selfwork
ready,why=selfwork.resource90()
assert ready,why
models=selfwork.code_models()
pool=selfwork.worker_plan(models)
assert len(pool)==15,"LIVE_MODEL_ROUTES_LESS_THAN_15_CAPABLE_SLOTS"
print(json.dumps({"preflight":"PASS","verified_live_model_routes":len({(a["url"],a.get("model")) for a in pool}),
 "worker_slots":len(pool),"owner_healthy":True,"stop_active":False,
 "target_cpu_gpu_pct":90,"combank_accepted":False}))
PY
# Running an additional scheduler over the same queue would duplicate work.
python3 - "$R" <<'PY' >"$CR/nox_selfwork15_516_legacy_check.txt" 2>&1 || hold LEGACY_SELFWORK_PROCESS_ACTIVE
from pathlib import Path
import os,subprocess,sys
root=Path(sys.argv[1])
for folder in Path("/proc").iterdir():
 if not folder.name.isdigit():continue
 try:
  pid=int(folder.name)
  if pid==os.getpid():continue
  cmd=(folder/"cmdline").read_bytes().split(b"\0")
  for i,tok in enumerate(cmd[:-1]):
   if tok.endswith(b"/selfwork.py") and cmd[i+1]==b"serve":
    raise SystemExit(75)
 except (OSError,ValueError):continue
x=subprocess.run(["supervisorctl","status","nox_selfwork"],capture_output=True,text=True,timeout=8)
if "RUNNING" in x.stdout.split():raise SystemExit(75)
print("legacy selfwork not running")
PY

CONF=/etc/supervisor/conf.d/nox_selfwork_auto15.conf
test -d /etc/supervisor/conf.d && test ! -L "$CONF" || hold SUPERVISOR_CONFIG_PATH_UNAVAILABLE
PYTHON="$R/venv/bin/python"
test -x "$PYTHON" || PYTHON="$(command -v python3)"
cat >"$STATE/nox_selfwork15_516_desired.conf" <<END
[program:nox_selfwork_auto15]
command=$PYTHON -B $R/razum/selfwork.py serve
directory=$R
environment=NOX_ROOT="$R",NOX_SELFWORK_MULTI15="1",NOX_SELFWORK_V4="1",NOX_SELFWORK_CONCURRENCY="15"
autostart=true
autorestart=true
startretries=5
stdout_logfile=$R/logs/selfwork_auto15.out
redirect_stderr=true
stopsignal=TERM
stopwaitsecs=30
END
if test -e "$CONF";then
 cmp -s "$CONF" "$STATE/nox_selfwork15_516_desired.conf" || hold EXISTING_AUTO15_SUPERVISOR_CONFIG_DIFFERS
else
 install -m 0600 "$STATE/nox_selfwork15_516_desired.conf" "$CONF" || hold SUPERVISOR_INSTALL_FAILED
fi
mkdir -p "$R/logs"
timeout 20 supervisorctl reread >/dev/null 2>&1 || hold SUPERVISOR_REREAD_FAILED
timeout 25 supervisorctl update >/dev/null 2>&1 || hold SUPERVISOR_UPDATE_FAILED
STATUS="$(timeout 8 supervisorctl status nox_selfwork_auto15 2>/dev/null || true)"
echo "NOX516_SUPERVISOR_STATUS=$STATUS"
case "$STATUS" in
  *RUNNING*) SUPERVISOR=RUNNING;STATE_CODE=STAGING_MODEL_SERVICE_RUNNING;REASON=PHYSICAL_INFERENCE_AND_NATIVE_TASKIDS_NOT_YET_PROVEN ;;
  *) SUPERVISOR=NOT_RUNNING;hold SUPERVISOR_WORKER_NOT_RUNNING ;;
esac
