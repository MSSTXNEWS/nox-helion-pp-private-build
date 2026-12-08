#!/usr/bin/env bash
# NOX K1 OneMind555 v3.1: only inbound executor is incumbent control poller.
# Prior v13.8/v2/v3 native effects must be reconciled, not blindly replayed.
# COLD35 never backed up; unique state and live HOT/WARM stay protected.
set -Eeuo pipefail
umask 077
export GIT_TERMINAL_PROMPT=0
ROOT=/workspace/nox
REPO="$ROOT/control_repo"
REL=deploy/nox_onemind_finish_v31.py
PIN=ab5a754af04dd61ef70122ccaa2ebe1dd12fed30
for folder in "$ROOT" "$ROOT/state" "$ROOT/control_reports" "$REPO/.git"; do
  [[ -d "$folder" && ! -L "$folder" ]] || { echo HOLD_K1_NATIVE_DIRECTORY; exit 75; }
done
[[ "$EUID" -eq 0 ]] || { echo HOLD_NATIVE_ROOT; exit 75; }
[[ "$(git -C "$REPO" symbolic-ref --quiet --short HEAD)" == ops-activate ]] || {
 echo HOLD_INCUMBENT_BRANCH; exit 75;
}
[[ -f "$REPO/$REL" && ! -L "$REPO/$REL" ]] || { echo HOLD_V31_SOURCE_MISSING; exit 75; }
[[ "$(git -C "$REPO" rev-parse --verify "HEAD:$REL")" == "$PIN" ]] || {
 echo HOLD_V31_SOURCE_PIN; exit 75;
}
[[ "$(git -C "$REPO" hash-object --no-filters "$REPO/$REL")" == "$PIN" ]] || {
 echo HOLD_V31_DIRTY_SOURCE; exit 75;
}
timeout -k 5s 40s python3 -I -B "$REPO/$REL" --selftest
timeout -k 5s 180s python3 -I -B "$REPO/$REL" --audit
set +e
timeout -k 5s 180s python3 -I -B "$REPO/$REL" --launch
LAUNCH=$?
set -e
echo "NOX_V31_NATIVE_LAUNCH_RC=$LAUNCH"
echo "NOX_V31_EXPECTED_RECEIPT=$ROOT/control_reports/NOX_ONEMIND_FULL_RECONCILE_V31.json"
if [[ "$LAUNCH" -eq 0 ]]; then
 echo NOX_V31_NATIVE_DISPATCHED_NOT_COMBANK_ACCEPTANCE
 exit 0
fi
echo HOLD_NATIVE_PREVIOUS_UNKNOWN_EFFECT_OR_STOP_DO_NOT_REPLAY
exit 75
