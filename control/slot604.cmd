#!/usr/bin/env bash
# NOX K1: deliver ONLY sanitized AUTO15 physical fleet receipt to the user's
# previously configured PERSONAL Drive OAuth remote. No new credentials.
set -Eeuo pipefail
umask 077
R=/workspace/nox/control_repo
P=deploy/nox_auto15_private_receipt_v12.py
PIN=8cc9e2f9cbbb003d5912539717478b51df541dc2
test -d "$R/.git" || { echo "HOLD_NO_CHECKOUT"; exit 75; }
test -f "$R/$P" && test ! -L "$R/$P" || { echo "HOLD_NO_SOURCE"; exit 75; }
test "$(git -C "$R" rev-parse --verify "HEAD:$P")" = "$PIN" || { echo "HOLD_COMMIT_PIN"; exit 75; }
test "$(git -C "$R" hash-object --no-filters "$R/$P")" = "$PIN" || { echo "HOLD_WORKTREE_PIN"; exit 75; }
python3 - "$R/$P" <<'PY'
from pathlib import Path
import sys
compile(Path(sys.argv[1]).read_bytes(),sys.argv[1],"exec")
print("NOX_AUTO15_SANITIZED_READBACK_SYNTAX_PASS")
PY
exec timeout -k 8s 85s python3 -B "$R/$P"
