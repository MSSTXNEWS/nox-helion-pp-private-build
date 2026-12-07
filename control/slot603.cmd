#!/usr/bin/env bash
# NOX K1 15 separate useful physical read-only diagnostic subagents.
# The production AUTO15/COMBANK gate stays HOLD until native owner attests.
# This source is intentionally non-secret: the GitHub repo is PUBLIC.
set -Eeuo pipefail
umask 077
R=/workspace/nox/control_repo
P=deploy/nox_auto15_physical_observers_v12.py
BLOB=40430e886f096cef3d4c4af79bc96950df121fad
test -d "$R/.git" || { echo "HOLD_NOT_K1_CHECKOUT"; exit 75; }
test -f "$R/$P" && test ! -L "$R/$P" || { echo "HOLD_OBSERVER_SOURCE"; exit 75; }
test "$(git -C "$R" rev-parse --verify "HEAD:$P")" = "$BLOB" || { echo "HOLD_COMMIT_PIN"; exit 75; }
test "$(git -C "$R" hash-object --no-filters "$R/$P")" = "$BLOB" || { echo "HOLD_WORKTREE_PIN"; exit 75; }
python3 - "$R/$P" <<'PY'
from pathlib import Path
import sys
compile(Path(sys.argv[1]).read_bytes(),sys.argv[1],"exec")
print("NOX_AUTO15_PHYSICAL_SOURCE_COMPILE_PASS")
PY
python3 -B "$R/$P" --selftest
echo "NOX_AUTO15_PHYSICAL_BOOT_ATTEMPT=STARTING PRODUCTION_AUTO15=NOT_ATTESTED"
exec timeout -k 8s 240s python3 -B "$R/$P" --boot
