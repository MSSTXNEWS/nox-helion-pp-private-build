#!/usr/bin/env bash
# NOX K1 MEGABOOT v12.5 -- single pinned control execution.
# G0-G2 safe native bootstrap; STOP/COMBANK/GPU-owner/AUTO15 stay protected.
set -Eeuo pipefail
umask 077
R=/workspace/nox/control_repo
test -d "$R/.git"
check() {
  local name="$1" pin="$2" in_tree in_worktree
  test -f "$R/$name" && test ! -L "$R/$name" || { echo "HOLD_SOURCE_MISSING:$name"; exit 75; }
  in_tree="$(git -C "$R" rev-parse --verify "HEAD:$name")"
  in_worktree="$(git -C "$R" hash-object --no-filters "$R/$name")"
  test "$pin" = "$in_tree" && test "$pin" = "$in_worktree" ||
    { echo "HOLD_SOURCE_DRIFT:$name"; exit 75; }
}
check deploy/nox_k1_native_boot_v12.py 57585ac6723bbf652f68a6769ebac64b697660ac
check deploy/nox_autonomic_micro_v12.py b266642e725b5f4fd01785139354cb3bade459dd
check deploy/nox_autonomic_full_boot_v12.json 36a7ac74648511150fdaaf07ac5c538357bbea4b
check deploy/nox_k1_megafast_census_v12.py 64f8a4af0849477a215b064edaca4dd02d936253
check deploy/nox_metacognition_v12.py 9e3dac90faced175843796863d0bbc0834680410
check deploy/nox_lymph_daemon.py aad9175bd63f8a02f7ed5aa8aa825e113e645abd
python3 - "$R/deploy/nox_k1_native_boot_v12.py" "$R/deploy/nox_autonomic_micro_v12.py" <<'PY'
from pathlib import Path
import sys
for p in sys.argv[1:]:
    compile(Path(p).read_bytes(),p,"exec")
print("NOX_MEGABOOT_SYNTAX_AND_SOURCE_PIN=PASS")
PY
exec timeout -k 8s 280s python3 -B "$R/deploy/nox_k1_native_boot_v12.py" --once
