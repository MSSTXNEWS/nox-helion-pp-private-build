#!/usr/bin/env bash
# NOX K1 v12.9: native coder model readiness, best-first + SHA-pinned CPU fallback.
# No test suites, duplicate queue/roles, production acceptance, reboot or G4 resets.
set -Eeuo pipefail
umask 077
R=/workspace/nox/control_repo
P=deploy/nox_coder_fastlane_v12_9.py
M=deploy/model_map.json
B=deploy/razum/brain_boot.py
require_pin() {
  local name="$1" pin="$2"
  test -f "$R/$name" && test ! -L "$R/$name" || { echo "HOLD_MISSING:$name"; exit 75; }
  test "$(git -C "$R" rev-parse --verify "HEAD:$name")" = "$pin" || { echo "HOLD_COMMIT_DRIFT:$name"; exit 75; }
  test "$(git -C "$R" hash-object --no-filters "$R/$name")" = "$pin" || { echo "HOLD_WORKTREE_DRIFT:$name"; exit 75; }
}
test -d "$R/.git" || { echo "HOLD_NO_K1_CHECKOUT"; exit 75; }
require_pin "$P" cc17b12b13a359f97d1dbc304c255f28f93fcd74
require_pin "$M" f45b6bed31d3008762f4539ae68acc06b62f465f
require_pin "$B" d87a651152a260e3d1a9bdc9ffd602b726dc3096
python3 - "$R/$P" "$R/$B" <<'PY'
from pathlib import Path
import sys
for p in sys.argv[1:]:
    compile(Path(p).read_bytes(),p,"exec")
print("NOX_CODER_FASTLANE_SOURCE_SYNTAX_VALIDATED TEST_SUITES=NOT_RUN")
PY
echo "NOX_CODER_FASTLANE_ACTIVATION=ATTEMPT HOST_REBOOT=DISABLED"
exec timeout -k 8s 680s python3 -I -B "$R/$P" --activate
