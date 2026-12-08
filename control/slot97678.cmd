#!/usr/bin/env bash
# NOX OneMind555 K1 v3: controlled recovery via the incumbent poller only.
# Native STOP, OwnerPort, queue, S03, COMBANK and GPU broker are not replaced.
# COLD35 weights: delete only if unused and hash-proven; NEVER create copies.
set -Eeuo pipefail
umask 077
export GIT_TERMINAL_PROMPT=0
ROOT=/workspace/nox
CONTROL="$ROOT/control_repo"
SOURCE=deploy/nox_onemind_finish_v3.py
PIN=cf55684df1e6dcedfa752a0a96a7acae8808fac3
for d in "$ROOT" "$ROOT/state" "$ROOT/control_reports" "$CONTROL/.git"; do
  [[ -d "$d" && ! -L "$d" ]] || { echo HOLD_K1_NATIVE_DIRECTORIES; exit 75; }
done
[[ "$EUID" -eq 0 ]] || { echo HOLD_K1_NATIVE_ROOT_REQUIRED; exit 75; }
[[ "$(git -C "$CONTROL" symbolic-ref --quiet --short HEAD)" == ops-activate ]] || {
  echo HOLD_NOX_CONTROL_BRANCH_CHANGED; exit 75;
}
[[ -f "$CONTROL/$SOURCE" && ! -L "$CONTROL/$SOURCE" ]] || {
  echo HOLD_NOX_V3_SOURCE_ABSENT; exit 75;
}
[[ "$(git -C "$CONTROL" rev-parse --verify "HEAD:$SOURCE")" == "$PIN" ]] || {
  echo HOLD_NOX_V3_HEAD_SOURCE_DRIFT; exit 75;
}
[[ "$(git -C "$CONTROL" hash-object --no-filters "$CONTROL/$SOURCE")" == "$PIN" ]] || {
  echo HOLD_NOX_V3_WORKTREE_SOURCE_DRIFT; exit 75;
}
timeout -k 5s 40s python3 -I -B "$CONTROL/$SOURCE" --selftest
# Read-only audit may run even while STOP is set. Mutations are checked separately.
timeout -k 5s 180s python3 -I -B "$CONTROL/$SOURCE" --audit
set +e
timeout -k 5s 180s python3 -I -B "$CONTROL/$SOURCE" --launch
LAUNCH_RC=$?
set -e
echo "NOX_V3_LAUNCH_RC=$LAUNCH_RC"
echo "NOX_V3_NATIVE_RECEIPT=$ROOT/control_reports/NOX_ONEMIND_FULL_RECONCILE_V3.json"
if [[ "$LAUNCH_RC" -eq 0 ]]; then
  echo NOX_V3_DISPATCHED_NOT_K1_COMBANK_ACCEPTANCE
  exit 0
fi
echo HOLD_NATIVE_V3_PRIOR_EFFECT_OR_OWNER_REASON_IN_HOST_LOG
exit 75
