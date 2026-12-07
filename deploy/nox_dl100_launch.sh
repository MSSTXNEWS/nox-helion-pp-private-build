#!/usr/bin/env bash
# NOX HELION K1 DL100: ORIGINAL FIRST-PARTY OPERATIONS CODE.
# One existing model map, one existing loader, 100 max logical channels.
# No backups; remove only SHA-identical unused model copies.
# No second queue, no deletion of unique weights, no services restarted.
set -Eeuo pipefail
umask 077
R="/workspace/nox"
[[ -d "$R/state" && -d "$R/control_reports" ]] || { echo "NOX_DL100=HOLD_WRONG_ROOT"; exit 75; }
REPO="$R/control_repo"
[[ -d "$REPO/.git" ]] || { echo "NOX_DL100=HOLD_CONTROL_REPO"; exit 75; }
command -v flock >/dev/null || { echo "NOX_DL100=HOLD_NO_FLOCK"; exit 75; }
command -v python3 >/dev/null || { echo "NOX_DL100=HOLD_NO_PYTHON"; exit 75; }
source_file="$REPO/deploy/nox_dl100_exact_clean.py"
loader_file="$REPO/deploy/load_all_models.py"
wrapper="$REPO/deploy/load_all_models.sh"
worker="$REPO/deploy/nox_dl100_worker_v12.py"
census="$REPO/deploy/nox_k1_megafast_census_v12.py"
for f in "$source_file" "$loader_file" "$wrapper" "$worker" "$census"; do
  [[ -f "$f" && ! -L "$f" ]] || { echo "NOX_DL100=HOLD_SOURCE_NOT_REGULAR $f"; exit 75; }
  relative="$(realpath --relative-to="$REPO" "$f")"
  tracked="$(git -C "$REPO" rev-parse "HEAD:$relative" 2>/dev/null || true)"
  actual="$(git -C "$REPO" hash-object --no-filters "$f" 2>/dev/null || true)"
  [[ -n "$tracked" && "$tracked" == "$actual" ]] || { echo "NOX_DL100=HOLD_SOURCE_DRIFT $relative"; exit 75; }
done
bash -n "$wrapper"
python3 -B "$source_file" --help >/dev/null
python3 -m py_compile "$loader_file" "$worker" "$census"
python3 -B "$worker" --selftest
timeout 30s python3 -B "$census" --once >"$R/control_reports/nox_k1_megafast_preflight.txt" 2>&1 || echo "NOX_MEGAFAST_CENSUS=UNAVAILABLE"
exec 9>"$R/state/nox_dl100_launch.lock"
flock -n 9 || { echo "NOX_DL100=HOLD_LAUNCH_ALREADY_RUNNING"; exit 75; }
REPORT="$R/control_reports/nox_dl100_launch.json"
LOG="$R/control_reports/nox_dl100_download.log"
CLEANLOG="$R/control_reports/nox_dl100_cleanup.log"
HEAD="$(git -C "$REPO" rev-parse HEAD)"
STATUS="STARTED_NOT_RECEIPTED"
WHY="AWAITING_DOWNLOAD_REPORT"
PID=""
CLEAN_RC=0
write_receipt() {
  NOX_DL100_STATUS="$STATUS" NOX_DL100_REASON="$WHY" NOX_DL100_PID="$PID" \
  NOX_DL100_HEAD="$HEAD" NOX_DL100_CLEAN_RC="$CLEAN_RC" \
  python3 - "$REPORT" "$R" <<'PY'
import datetime,json,os,pathlib,shutil,sys,tempfile
p=pathlib.Path(sys.argv[1]);root=pathlib.Path(sys.argv[2])
data={"schema":"nox.k1.dl100.launch.v1",
 "observed_at_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
 "state":os.environ["NOX_DL100_STATUS"],"reason":os.environ["NOX_DL100_REASON"],
 "source_head":os.environ["NOX_DL100_HEAD"],
 "requested_max_download_channels":100,
 "actual_parallel_connections":"NOT_MEASURED",
 "worker_pid":os.environ["NOX_DL100_PID"] or None,
 "cleanup_exit_code":int(os.environ["NOX_DL100_CLEAN_RC"]),
 "disk_free_bytes":shutil.disk_usage(root).free,
 "real_downloaded_count":"AWAITING_NATIVE_LOADER_REPORT",
 "unique_weights_deleted":False,"backups_created":False,
 "model_services_restarted":False,"nox_auto15_running":"UNVERIFIED",
 "original_code_only":True}
fd,tmp=tempfile.mkstemp(prefix=".nox-dl100-",dir=str(p.parent))
try:
 with os.fdopen(fd,"w") as f:
  json.dump(data,f,ensure_ascii=False,sort_keys=True);f.write("\n");f.flush();os.fsync(f.fileno())
 os.chmod(tmp,0o600);os.replace(tmp,p)
finally:
 if os.path.exists(tmp):os.unlink(tmp)
print("NOX_DL100_RECEIPT="+json.dumps(data,ensure_ascii=False,sort_keys=True))
PY
}
trap write_receipt EXIT
# Cleanup only proven redundant bytes, never unique or in-use weights.
set +e
timeout -k 5s 160s python3 -B "$source_file" --root "$R" --apply >"$CLEANLOG" 2>&1
CLEAN_RC=$?
set -e
if [[ "$CLEAN_RC" -ne 0 ]]; then
  echo "NOX_DL100_CLEANUP=HOLD rc=$CLEAN_RC (no unverified deletion)"
fi
# Native cross-process locks are authoritative; pgrep -f previously matched
# our own enclosing shell and caused false HOLD_EXISTING_DOWNLOADER.
for existing_lock in "$R/state/sequence.lock" "$R/state/download_all.lock" "$R/state/cleanup_detail.lock"; do
  if ! flock -n "$existing_lock" -c true; then
    STATUS="HOLD_EXISTING_DOWNLOADER"
    WHY="LOCK_BUSY_$(basename "$existing_lock")"
    exit 75
  fi
done
# Conservative floor accounts for HF cache and metadata beyond reserved model size.
FREE_KB="$(df -Pk "$R" | awk 'NR==2 {print $4}')"
[[ "$FREE_KB" =~ ^[0-9]+$ ]] || { STATUS="HOLD_DISK_UNKNOWN";WHY="NO_DF";exit 75; }
if (( FREE_KB < 12000000 )); then
  STATUS="HOLD_DISK_RESERVE"
  WHY="DISK_BELOW_12_GB_AFTER_DUPLICATE_CLEANUP"
  exit 75
fi
# One original worker owns the entire native loader lifecycle and publishes a
# separate final report. It computes effective workers from real disk and cgroup.
# No model service starts, no S03/COMBANK writes, no external backup copies.
nohup setsid python3 -B "$worker" --root "$R" >"$LOG" 2>&1 < /dev/null &
PID="$!"
sleep 2
if ! kill -0 "$PID" 2>/dev/null; then
  STATUS="CHECK_FINAL_RECEIPT"
  WHY="WORKER_EXITED_QUICKLY_CHECK_NOX_DL100_FINAL_JSON"
  exit 0
fi
STATUS="NATIVE_WORKER_STARTED"
WHY="AWAIT_N0X_DL100_FINAL_JSON_FOR_REAL_DOWNLOAD_COUNTS"
echo "NOX_DL100_PROCESS=$PID POOL_MAX=100 ADAPTIVE=1 FINAL_RECEIPT=$R/control_reports/nox_dl100_final.json"
