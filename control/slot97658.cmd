#!/usr/bin/env bash
# NOX v13.3 global cleanup: exact-only native apply after fresh inventory.
# Fails closed on missing 97657 full-plan, K1 owner, STOP or v12.12 FINAL.
set -Eeuo pipefail
umask 077
R=/workspace/nox/control_repo
test -d "$R/.git" && test -d /workspace/nox/state && test -d /workspace/nox/control_reports || { echo "HOLD_NATIVE_ROOT"; exit 75; }
pin() {
  test -f "$R/$1" && test ! -L "$R/$1" || { echo "HOLD_SOURCE:$1"; exit 75; }
  test "$(git -C "$R" rev-parse --verify "HEAD:$1")" = "$2" || { echo "HOLD_GIT_PIN:$1"; exit 75; }
  test "$(git -C "$R" hash-object --no-filters "$R/$1")" = "$2" || { echo "HOLD_DIRTY_SOURCE:$1"; exit 75; }
}
pin deploy/nox_global_cleanup_v13_3.py 5b4cbba7209991dcb756770f1feabf1e2745472e
pin deploy/nox_dl100_exact_clean.py 44dd46da17a1d1c35f4a27f04a9b978332d4bcb1
pin deploy/model_map.json f45b6bed31d3008762f4539ae68acc06b62f465f
echo 'NOX_V13_3_GLOBAL_CLEAN APPLY_ATTEMPT; exact SHA duplicate weights+old bytecode only'
exec timeout -k 8s 825s python3 -I -B "$R/deploy/nox_global_cleanup_v13_3.py" --apply
