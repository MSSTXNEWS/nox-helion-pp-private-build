#!/usr/bin/env bash
# NOX v12.12 K1 | SMOKE | one native poller, no extra owner or queue
# One release attempt, exact pinned sources. Abort on any previous HOLD.
set -Eeuo pipefail
umask 077
R=/workspace/nox/control_repo
test -d "$R/.git" || { echo "HOLD_NO_K1_CHECKOUT"; exit 75; }
test -d /workspace/nox/state && test -d /workspace/nox/control_reports || { echo "HOLD_NO_NATIVE_STATE"; exit 75; }
check() {
  test -f "$R/$1" && test ! -L "$R/$1" || { echo "HOLD_MISSING:$1"; exit 75; }
  test "$(git -C "$R" rev-parse --verify "HEAD:$1")" = "$2" || { echo "HOLD_TRACKED_SHA:$1"; exit 75; }
  test "$(git -C "$R" hash-object --no-filters "$R/$1")" = "$2" || { echo "HOLD_DIRTY_SHA:$1"; exit 75; }
}
check "deploy/nox_megarelease_v12_12.py" "3ca458f2fd71d531863b0f641957b17be97a9616"
check "deploy/nox_supercode_v12_contract.json" "d8c0dce6d8be7173b8767b00b2b96c66a392f725"
check "deploy/model_map.json" "f45b6bed31d3008762f4539ae68acc06b62f465f"
check "deploy/nox_micro_runtime_policy_v12_6.json" "ddfe7dd4f531f62ce68170efccd0706923fe0a8a"
check "deploy/nox_micro_weight_proof_v12_10.py" "c00d677a5b6fb4dfc7a3670fe718a80511a2418a"
echo "NOX_V1212_K1_PHASE=SMOKE ATTEMPT_STARTING; BACKUPS=NONE; HOST_REBOOT=NO"
exec timeout -k 8s 840s python3 -I -B "$R/deploy/nox_megarelease_v12_12.py" --phase "smoke"
