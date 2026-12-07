#!/usr/bin/env bash
# NOX K1 EXPRESS MINI MODELS: download and CPU integration. No test suites.
# Old weights, original S03, queue, MAIN GPU, host OS are untouched.
set -Eeuo pipefail
umask 077
R=/workspace/nox/control_repo
P=deploy/nox_micro_fastlane_v12_10.py
check() {
  local name="$1" sha="$2"
  test -d "$R/.git" || { echo "HOLD_NO_K1_GIT"; exit 75; }
  test -f "$R/$name" && test ! -L "$R/$name" || { echo "HOLD_MISSING:$name"; exit 75; }
  test "$(git -C "$R" rev-parse --verify "HEAD:$name")" = "$sha" || { echo "HOLD_TRACKED_SHA:$name"; exit 75; }
  test "$(git -C "$R" hash-object --no-filters "$R/$name")" = "$sha" || { echo "HOLD_WORKTREE_SHA:$name"; exit 75; }
}
check "$P" 20e0ebd79b3270331555d5f2d0246fccd1896e17
check deploy/nox_micro_weight_proof_v12_10.py c00d677a5b6fb4dfc7a3670fe718a80511a2418a
check deploy/model_map.json f45b6bed31d3008762f4539ae68acc06b62f465f
check deploy/nox_micro_runtime_policy_v12_6.json ddfe7dd4f531f62ce68170efccd0706923fe0a8a
check deploy/nox_model_printpatch_manifest_v12_6.json 543550860e6293b9030b4d342f6dae8e5db4ac2f
check deploy/load_all_models.sh 5a8efbc9bf553770b180728bf92ee7a6539e3dc3
check deploy/load_all_models.py 40fdea5678f154dea4cd13379e6f2308ecb1b566
python3 - "$R/$P" <<'PY'
from pathlib import Path
import sys
compile(Path(sys.argv[1]).read_bytes(),sys.argv[1],"exec")
print("NOX_MICRO_FAST_V1210_SYNTAX_VALID_NO_TEST_SUITES",flush=True)
PY
timeout -k 2s 15s python3 -I -B "$R/deploy/nox_micro_weight_proof_v12_10.py" --selftest
echo "NOX_MICRO_FAST_V1210_K1_ATTEMPT=STARTING MODE=EXPRESS NO_REBOOT=1 REHASH=REQUIRED"
exec timeout -k 8s 730s python3 -I -B "$R/$P" --apply
