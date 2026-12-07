#!/usr/bin/env bash
# NOX v12.9 · physical K1 hardware-fit and full logical canon census.
# One existing poller, no second daemon, no training or model/queue mutation.
set -Eeuo pipefail
umask 077
R=/workspace/nox/control_repo
P=deploy/nox_hardware_fit_v12_9.py
REG=deploy/nox_supercode_v12_contract.json
GAPS=deploy/nox_gap_perf_sources_v12_9.json
test -d "$R/.git" || { echo "HOLD_NO_TRUSTED_K1_REPO"; exit 75; }
test -d /workspace/nox/state && test -d /workspace/nox/control_reports || { echo "HOLD_NO_OWNER_STATE"; exit 75; }
check_source() {
  local name="$1" sha="$2"
  test -f "$R/$name" && test ! -L "$R/$name" || { echo "HOLD_MISSING:$name"; exit 75; }
  test "$(git -C "$R" rev-parse --verify "HEAD:$name")" = "$sha" || { echo "HOLD_TRACKED_SHA:$name"; exit 75; }
  test "$(git -C "$R" hash-object --no-filters "$R/$name")" = "$sha" || { echo "HOLD_WORKTREE_SHA:$name"; exit 75; }
}
check_source "$P" ac70a3609ca2f4c3ac676308d4f42581eb64a263
check_source "$REG" ea1b9ee91d765caff517e9a9a130dd93f7ed749f
check_source "$GAPS" 922007e0c2a5e92005f5ae57ee74dbcd1d68cad0
echo "NOX_V129_SOURCE_PINNED=YES; PHYSICAL_EXECUTION_NOT_YET_PROVEN"
python3 - "$R/$P" <<'PY'
from pathlib import Path
import sys
compile(Path(sys.argv[1]).read_bytes(),sys.argv[1],"exec")
print("NOX_V129_SYNTAX_PASS_NO_LIVE_MODEL",flush=True)
PY
timeout -k 5s 15s python3 -I -B "$R/$P" --selftest
echo "NOX_V129_RESOURCE_AUDIT_ATTEMPT=STARTING"
exec timeout -k 8s 75s python3 -I -B "$R/$P" --audit
