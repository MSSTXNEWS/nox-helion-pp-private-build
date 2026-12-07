#!/usr/bin/env bash
# NOX v13.3 global cleanup: full inventory, K1 existing one-shot poller.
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
echo 'NOX_V13_3_GLOBAL_CLEAN PLAN_INVENTORY; no deletion/reboot'
exec timeout -k 8s 825s python3 -I -B "$R/deploy/nox_global_cleanup_v13_3.py" --plan
