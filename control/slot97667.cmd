#!/usr/bin/env bash
# NOX v13.7 — native K1 physical readback, not source-only PASS.
# Reuses incumbent fleet status and model map; no destructive effects.
set -Eeuo pipefail
umask 077
export GIT_TERMINAL_PROMPT=0
R=/workspace/nox/control_repo
[[ -d "$R/.git" && -d /workspace/nox/state && -d /workspace/nox/control_reports ]] || { echo HOLD_K1_NATIVE_ROOT; exit 75; }
[[ "$(git -C "$R" symbolic-ref --quiet --short HEAD)" == "ops-activate" ]] || { echo HOLD_CONTROL_BRANCH; exit 75; }
pin() {
  local rel="$1" blob="$2"
  [[ -f "$R/$rel" && ! -L "$R/$rel" ]] || { echo "HOLD_MISSING:$rel"; exit 75; }
  [[ "$(git -C "$R" rev-parse --verify "HEAD:$rel")" == "$blob" ]] || { echo "HOLD_HEAD:$rel"; exit 75; }
  [[ "$(git -C "$R" hash-object --no-filters "$R/$rel")" == "$blob" ]] || { echo "HOLD_WORKTREE:$rel"; exit 75; }
}
pin deploy/nox_v137_global_readback.py 334ccdd1e1255e111d2b0806605446bac70b301b
pin deploy/nox_auto15_native_megafleet_v12_8.py 313f798177fdb3c98781ccf0f1487635f52f4282
pin deploy/model_map.json f45b6bed31d3008762f4539ae68acc06b62f465f
echo "NOX_V137_READBACK: physical evidence, model census and native receipts, no fake COMBANK"
timeout -k 3s 100s python3 -I -B "$R/deploy/nox_v137_global_readback.py" --once
