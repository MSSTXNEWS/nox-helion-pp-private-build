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
for f in "$source_file" "$loader_file" "$wrapper"; do
  [[ -f "$f" && ! -L "$f" ]] || { echo "NOX_DL100=HOLD_SOURCE_NOT_REGULAR $f"; exit 75; }
  relative="$(realpath --relative-to="$REPO" "$f")"
  tracked="$(git -C "$REPO" rev-parse "HEAD:$relative" 2>/dev/null || true)"
  actual="$(git -C "$REPO" hash-object --no-filters "$f" 2>/dev/null || true)"
  [[ -n "$tracked" && "$tracked" == "$actual" ]] || { echo "NOX_DL100=HOLD_SOURCE_DRIFT $relative"; exit 75; }
done
bash -n "$wrapper"
python3 -B "$source_file" --help >/dev/null
python3 -m py_compile "$loader_file"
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
# An additional model downloader or sequence owns its original lock. Do not fork another.
if pgrep -f '[n]ox_sequence.py|[d]l_daemon.py|[d]ownload_all.py|[l]oad_all_models.py' >/dev/null; then
  STATUS="HOLD_EXISTING_DOWNLOADER"
  WHY="ONE_MODEL_LOADER_AT_A_TIME"
  exit 75
fi
# Conservative floor accounts for HF cache and metadata beyond reserved model size.
FREE_KB="$(df -Pk "$R" | awk 'NR==2 {print $4}')"
[[ "$FREE_KB" =~ ^[0-9]+$ ]] || { STATUS="HOLD_DISK_UNKNOWN";WHY="NO_DF";exit 75; }
if (( FREE_KB < 12000000 )); then
  STATUS="HOLD_DISK_RESERVE"
  WHY="DISK_BELOW_12_GB_AFTER_DUPLICATE_CLEANUP"
  exit 75
fi
# No model service starts, no model warming, no heavy or gated downloads.
# 100 is a maximum worker-pool capacity, not a claim that 100 files are needed.
export NOX_ROOT="$R" NOX_DEPLOY_DIR="$REPO/deploy"
export NOX_DL_WORKERS=100 NOX_DL_FILE_WORKERS=1
export NOX_PLACEMENT=disk NOX_LOAD_SERVE=0 NOX_LOAD_WARM=0
export NOX_LOAD_GPU_TIER=0 NOX_LOAD_HEAVY=0
export NOX_DL_FLOOR_GB=10 NOX_RAM_HEADROOM_GB=16
export NOX_LOAD_UPDATE_DOC=0 NOX_CPU_THREADS=4
export NOX_LOAD_SKIP="gpt-oss-120b,body-mtp,ctx-7b-1m,ctx-14b-1m,skywork-reward,bespoke-minicheck-7b,lynx-8b,skywork-vl-reward,math-prm,flux2-klein-4b,ace-step-1.5,prompt-guard"
export CUDA_VISIBLE_DEVICES=""
nohup setsid bash "$REPO/deploy/load_all_models.sh" >"$LOG" 2>&1 < /dev/null &
PID="$!"
sleep 2
if ! kill -0 "$PID" 2>/dev/null; then
  STATUS="HOLD_LOADER_EXITED"
  WHY="CHECK_DOWNLOAD_LOG"
  exit 75
fi
STATUS="DOWNLOADER_PROCESS_STARTED"
WHY="WAIT_FOR_EXACT_DOWNLOADED_MANIFEST_AND_SHA_READBACK"
echo "NOX_DL100_PROCESS=$PID POOL=100 DISK_FLOOR_GB=10 NOX_ORIGINAL_CODE_ONLY=1"
