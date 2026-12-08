#!/usr/bin/env bash
# NOX OneMind555 K1 v2: existing control poller dispatches ONE guarded transaction.
# COLD35 deleted without weight copies only when native SHA/lease checks pass.
# Download only the 56 canonical HOT/WARM; no new queue/owner/COMBANK/S03.
set -Eeuo pipefail
umask 077
export GIT_TERMINAL_PROMPT=0
R=/workspace/nox
C="$R/control_repo"
P=deploy/nox_onemind_finish_v2.py
SHA=0603b105503c20e857a146a911f54def74547665
for d in "$R" "$R/state" "$R/control_reports" "$C/.git"; do
  [[ -d "$d" && ! -L "$d" ]] || { echo HOLD_K1_NATIVE_ROOT; exit 75; }
done
[[ "$EUID" -eq 0 ]] || { echo HOLD_K1_ROOT_REQUIRED; exit 75; }
[[ "$(git -C "$C" symbolic-ref --quiet --short HEAD)" == ops-activate ]] || {
  echo HOLD_CONTROL_BRANCH; exit 75;
}
[[ -f "$C/$P" && ! -L "$C/$P" ]] || { echo HOLD_SCRIPT_MISSING; exit 75; }
[[ "$(git -C "$C" rev-parse --verify "HEAD:$P")" == "$SHA" ]] || {
  echo HOLD_SOURCE_PIN; exit 75;
}
[[ "$(git -C "$C" hash-object --no-filters "$C/$P")" == "$SHA" ]] || {
  echo HOLD_SCRIPT_WORKTREE_DRIFT; exit 75;
}
for flag in STOP STOP_ALL stop.active stop_global NOX_STOP owner_stop.active; do
  [[ ! -e "$R/state/$flag" && ! -L "$R/state/$flag" ]] || {
    echo "HOLD_OWNER_STOP:$flag"; exit 75;
  }
done
python3 -I -B "$C/$P" --selftest
timeout -k 5s 110s python3 -I -B "$C/$P" --audit
timeout -k 5s 45s python3 -I -B "$C/$P" --launch
echo "NOX_ONEMIND_FULL_V2_DISPATCH_REQUESTED_NOT_K1_ACCEPTANCE"
echo "RECEIPT: $R/control_reports/NOX_ONEMIND_FULL_RECONCILE_V2.json"
