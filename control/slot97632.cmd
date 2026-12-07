#!/usr/bin/env bash
# NOX SuperCode v12.8 · K1 P1 native activation request.
# This is a safe, source-locked onepass through the EXISTING control poller.
# No old model deletion, S03/COMBANK mutation, GPU preemption or server reboot.
set -Eeuo pipefail
umask 077
R=/workspace/nox/control_repo
P=deploy/nox_supercode_v12_8_rollout.py
REG=deploy/nox_supercode_v12_contract.json
SCRIPT_PIN=78918a123f88f3782986ab1d6c05a8f60c833468
REG_PIN=47327708bc89ff3fe71d78e9fc230fe6e32183bc
test -d "$R/.git" || { echo "HOLD_NO_K1_CHECKOUT"; exit 75; }
test -d /workspace/nox/state && test -d /workspace/nox/control_reports || { echo "HOLD_NO_K1_STATE"; exit 75; }
for pair in "$P:$SCRIPT_PIN" "$REG:$REG_PIN"; do
  path="${pair%%:*}"; pin="${pair#*:}"
  test -f "$R/$path" && test ! -L "$R/$path" || { echo "HOLD_SOURCE_MISSING:$path"; exit 75; }
  test "$(git -C "$R" rev-parse --verify "HEAD:$path")" = "$pin" || { echo "HOLD_SOURCE_COMMIT_DRIFT:$path"; exit 75; }
  test "$(git -C "$R" hash-object --no-filters "$R/$path")" = "$pin" || { echo "HOLD_SOURCE_WORKTREE_DRIFT:$path"; exit 75; }
done
python3 - "$R/$P" <<'PY'
from pathlib import Path
import sys
compile(Path(sys.argv[1]).read_bytes(), sys.argv[1], "exec")
print("NOX_SUPERCODE_V128_PYTHON_SYNTAX_PASS", flush=True)
PY
echo "NOX_SUPERCODE_V128_ATTEMPT=STARTING; K1_PASS_NOT_YET_PROVEN"
exec timeout -k 8s 720s python3 -I -B "$R/$P"
