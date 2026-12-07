#!/usr/bin/env bash
# NOX K1 P1 FIRST REAL NATIVE TASK: one attempt, no tests, no reboot.
# Native owner is the only executor. Missing trusted owner -> HOLD.
set -Eeuo pipefail
umask 077
R=/workspace/nox/control_repo
P=deploy/nox_p1_first_native_v12_6_1.py
PIN=a9d32c523f555f11e8590cc56408cff6a3dfd2f1
test -d "$R/.git" || { echo "HOLD_NO_K1_CHECKOUT"; exit 75; }
test -f "$R/$P" && test ! -L "$R/$P" || { echo "HOLD_SOURCE_MISSING"; exit 75; }
test "$(git -C "$R" rev-parse --verify "HEAD:$P")" = "$PIN" || { echo "HOLD_SOURCE_COMMIT_PIN"; exit 75; }
test "$(git -C "$R" hash-object --no-filters "$R/$P")" = "$PIN" || { echo "HOLD_SOURCE_WORKTREE_PIN"; exit 75; }
echo "NOX_P1_LAUNCH_REQUESTED=1 TEST_SUITES=SKIPPED REBOOT=SKIPPED"
exec timeout -k 8s 110s python3 -B "$R/$P" --once
