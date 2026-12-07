#!/usr/bin/env bash
# NOX v12.8 — guarded AUTO15 physical fleet, one-time install by native poller.
# No test suites, no host reboot, no second task queue or COMBANK writer.
set -Eeuo pipefail
umask 077
R=/workspace/nox/control_repo
P=deploy/nox_auto15_native_megafleet_v12_8.py
PIN=313f798177fdb3c98781ccf0f1487635f52f4282
test -d "$R/.git" || { echo "HOLD_NO_K1_CHECKOUT"; exit 75; }
test -f "$R/$P" && test ! -L "$R/$P" || { echo "HOLD_NO_SOURCE"; exit 75; }
test "$(git -C "$R" rev-parse --verify "HEAD:$P")" = "$PIN" || { echo "HOLD_SOURCE_COMMIT_DRIFT"; exit 75; }
test "$(git -C "$R" hash-object --no-filters "$R/$P")" = "$PIN" || { echo "HOLD_SOURCE_WORKTREE_DRIFT"; exit 75; }
python3 - "$R/$P" <<'PY'
from pathlib import Path
import sys
compile(Path(sys.argv[1]).read_bytes(),sys.argv[1],"exec")
print("NOX_AUTO15_NATIVE_SOURCE_SYNTAX_VALIDATED TEST_SUITES=NOT_RUN")
PY
echo "NOX_AUTO15_NATIVE_MEGA_INSTALL=ATTEMPT HOST_REBOOT=DISABLED"
exec timeout -k 8s 215s python3 -I -B "$R/$P" --install
