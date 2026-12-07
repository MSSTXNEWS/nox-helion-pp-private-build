#!/usr/bin/env bash
# NOX v13.3 global cleanup | ONE SHOT | existing K1 native poller
# Full inventory first. Native delete requires v12.12 FINAL, owner and STOP proof.
set -Eeuo pipefail
umask 077
R=/workspace/nox/control_repo
test -d "$R/.git" || { echo "HOLD_NATIVE_CHECKOUT"; exit 75; }
test -d /workspace/nox/state && test -d /workspace/nox/control_reports || { echo "HOLD_NATIVE_STATE"; exit 75; }
pin() {
  test -f "$R/$1" && test ! -L "$R/$1" || { echo "HOLD_SOURCE:$1"; exit 75; }
  test "$(git -C "$R" rev-parse --verify "HEAD:$1")" = "$2" || { echo "HOLD_GIT_PIN:$1"; exit 75; }
  test "$(git -C "$R" hash-object --no-filters "$R/$1")" = "$2" || { echo "HOLD_DIRTY_SOURCE:$1"; exit 75; }
}
pin deploy/nox_global_cleanup_v13_3.py 93589835255eabeb3db0a16ddfcd108a447754d1
pin deploy/nox_dl100_exact_clean.py 44dd46da17a1d1c35f4a27f04a9b978332d4bcb1
pin deploy/model_map.json f45b6bed31d3008762f4539ae68acc06b62f465f
echo 'NOX_V13_3_GLOBAL_CLEAN FULL_INVENTORY; backup=none; host_reboot=no'
timeout -k 8s 840s python3 -I -B "$R/deploy/nox_global_cleanup_v13_3.py" --plan
echo 'NOX_V13_3_GLOBAL_CLEAN APPLY_ATTEMPT; native FINAL + owner + STOP proof required'
exec timeout -k 8s 840s python3 -I -B "$R/deploy/nox_global_cleanup_v13_3.py" --apply
