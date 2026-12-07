#!/usr/bin/env bash
# NOX K1 v12.11 - bounded native read-only census of actual autonomy blockers.
# No source overwrite, model change, S03/COMBANK write, new queue, or restart.
set -Eeuo pipefail
umask 077
R=/workspace/nox/control_repo
P=deploy/nox_autonomy_audit_v12_11.py
C=deploy/nox_v4/autonomy_fabric_v12_11.py
pin() {
  local name="$1" sha="$2"
  test -f "$R/$name" && test ! -L "$R/$name" || { echo "HOLD_MISSING:$name"; exit 75; }
  test "$(git -C "$R" rev-parse --verify "HEAD:$name")" = "$sha" || { echo "HOLD_TRACKED_SHA:$name"; exit 75; }
  test "$(git -C "$R" hash-object --no-filters "$R/$name")" = "$sha" || { echo "HOLD_WORKTREE_SHA:$name"; exit 75; }
}
test -d "$R/.git" || { echo "HOLD_K1_CHECKOUT"; exit 75; }
pin "$P" b2c4bd026d1a1ce3af294960ae3e03ab10ed76e9
pin "$C" a14569e019f4da01eda001ab0f089fc2688a39ca
python3 - "$R/$P" "$R/$C" <<'PY'
from pathlib import Path
import sys
for p in sys.argv[1:]:
    compile(Path(p).read_bytes(),p,"exec")
print("NOX_AUTONOMY_V1211_SYNTAX_CHECK=PASS_NARROW")
PY
echo "NOX_AUTONOMY_V1211_K1_READBACK_ATTEMPT=STARTING; NO_COMBANK_WRITES"
exec timeout -k 8s 75s python3 -I -B "$R/$P" --once
