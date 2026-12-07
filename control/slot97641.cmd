#!/usr/bin/env bash
# NOX K1 stage 2: download four approved mini-models and register CPU on demand.
# Runs after one-shot legacy cleanup, without file backups, OS reboot, or GPU swap.
set -Eeuo pipefail
umask 077
R=/workspace/nox/control_repo
test -d "$R/.git" || { echo HOLD_NO_K1_CHECKOUT; exit 75; }
python3 - <<'PY'
from pathlib import Path
import json
p=Path("/workspace/nox/control_reports/NOX_LEGACY_RETIRE_V12_11.json")
try:
    d=json.loads(p.read_bytes())
    assert d.get("schema")=="nox.legacy.retire.v12.11"
    assert d.get("status") in ("DELETED_VERIFIED_SCOPE","NOTHING_TO_RETIRE")
except (AssertionError,OSError,ValueError,TypeError):
    print("HOLD_LEGACY_CLEANUP_NATIVE_RECEIPT",flush=True)
    raise SystemExit(75)
PY
check() {
  test -f "$R/$1" && test ! -L "$R/$1" || { echo "HOLD_FILE:$1"; exit 75; }
  test "$(git -C "$R" rev-parse --verify "HEAD:$1")" = "$2" || { echo "HOLD_GIT_PIN:$1"; exit 75; }
  test "$(git -C "$R" hash-object --no-filters "$R/$1")" = "$2" || { echo "HOLD_WORKTREE_PIN:$1"; exit 75; }
}
check deploy/nox_micro_fastlane_v12_10.py 20e0ebd79b3270331555d5f2d0246fccd1896e17
check deploy/nox_micro_weight_proof_v12_10.py c00d677a5b6fb4dfc7a3670fe718a80511a2418a
check deploy/model_map.json f45b6bed31d3008762f4539ae68acc06b62f465f
check deploy/nox_micro_runtime_policy_v12_6.json ddfe7dd4f531f62ce68170efccd0706923fe0a8a
check deploy/nox_model_printpatch_manifest_v12_6.json 543550860e6293b9030b4d342f6dae8e5db4ac2f
check deploy/load_all_models.sh 5a8efbc9bf553770b180728bf92ee7a6539e3dc3
check deploy/load_all_models.py 40fdea5678f154dea4cd13379e6f2308ecb1b566
timeout -k 2s 15s python3 -I -B "$R/deploy/nox_micro_weight_proof_v12_10.py" --selftest
echo "NOX_V1211_FOUR_MICROS_K1_ATTEMPT=STARTING NO_BACKUP=1"
exec timeout -k 8s 765s python3 -I -B "$R/deploy/nox_micro_fastlane_v12_10.py" --apply
