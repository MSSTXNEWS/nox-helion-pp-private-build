#!/usr/bin/env bash
# NOX v12.12 K1 | BOOT | one native poller, no extra owner or queue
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
check "deploy/nox_megarelease_v12_12.py" "79a6c3c8f5ced8f6fa70914c02364b423b690938"
check "deploy/nox_supercode_v12_contract.json" "d8c0dce6d8be7173b8767b00b2b96c66a392f725"
check "deploy/model_map.json" "f45b6bed31d3008762f4539ae68acc06b62f465f"
check "deploy/nox_micro_runtime_policy_v12_6.json" "ddfe7dd4f531f62ce68170efccd0706923fe0a8a"
check "deploy/nox_no_backup_autostart_v12_11.py" "0c51606e09bc20d7485b8afc54d652a43267334a"
check "deploy/nox_auto15_native_megafleet_v12_8.py" "313f798177fdb3c98781ccf0f1487635f52f4282"
check "deploy/nox_k1_native_boot_v12.py" "57585ac6723bbf652f68a6769ebac64b697660ac"
check "deploy/nox_autonomic_full_boot_v12.json" "36a7ac74648511150fdaaf07ac5c538357bbea4b"
echo "NOX_V1212_K1_PHASE=BOOT ATTEMPT_STARTING; BACKUPS=NONE; HOST_REBOOT=NO"
exec timeout -k 8s 840s python3 -I -B "$R/deploy/nox_megarelease_v12_12.py" --phase "boot"
