#!/usr/bin/env bash
# NOX HELION OneMind555 v4 — ONE entrypoint of the EXISTING nox_control_poll.
# A source-approved native transaction, NOT another scheduler/owner/queue.
# Never back up COLD weights; never remove active HOT/WARM or unique S03 data.
set -Eeuo pipefail
umask 077
export GIT_TERMINAL_PROMPT=0
ROOT=/workspace/nox
REPO="$ROOT/control_repo"
REL=deploy/nox_onemind_executor_v4.py
PIN=2da16b44558021429c824f57966f2718ec758f48
for dir in "$ROOT" "$ROOT/state" "$ROOT/control_reports" "$REPO/.git"; do
  [[ -d "$dir" && ! -L "$dir" ]] || { echo HOLD_K1_NATIVE_ROOT; exit 75; }
done
[[ "$EUID" -eq 0 ]] || { echo HOLD_NATIVE_ROOT_REQUIRED; exit 75; }
[[ "$(git -C "$REPO" symbolic-ref --quiet --short HEAD)" == ops-activate ]] || {
  echo HOLD_CONTROL_BRANCH_DRIFT; exit 75;
}
[[ -f "$REPO/$REL" && ! -L "$REPO/$REL" ]] || {
  echo HOLD_ONEMIND_V4_MISSING_SOURCE; exit 75;
}
[[ "$(git -C "$REPO" rev-parse --verify "HEAD:$REL")" == "$PIN" ]] || {
  echo HOLD_SOURCE_PIN_MISMATCH; exit 75;
}
[[ "$(git -C "$REPO" hash-object --no-filters "$REPO/$REL")" == "$PIN" ]] || {
  echo HOLD_WORKTREE_SOURCE_DRIFT; exit 75;
}
timeout -k 5s 45s python3 -I -B "$REPO/$REL" --selftest
timeout -k 5s 120s python3 -I -B "$REPO/$REL" --audit
set +e
timeout -k 5s 120s python3 -I -B "$REPO/$REL" --launch
LAUNCH=$?
set -e
echo "NOX_V4_LAUNCH_RC=$LAUNCH"
echo "NOX_V4_EXPECTED_RECEIPT=$ROOT/control_reports/NOX_ONEMIND_NATIVE_COVERAGE_V4.json"
if [[ "$LAUNCH" -eq 0 ]]; then
 echo NOX_V4_SOURCE_PINNED_DISPATCHED_NOT_FULL_ACCEPTANCE
 exit 0
fi
echo HOLD_NATIVE_STOP_OR_PREVIOUS_UNKNOWN_EFFECT_NO_REPLAY
exit 75
