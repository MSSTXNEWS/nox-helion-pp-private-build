#!/usr/bin/env bash
# NOX K1: passport v12.11 -> Supervisor guardian v5. One incumbent poller,
# no second owner/queue/COMBANK/S03 and no copying COLD weights.
set -Eeuo pipefail
umask 077
export GIT_TERMINAL_PROMPT=0
ROOT=/workspace/nox
REPO="$ROOT/control_repo"
REL=deploy/nox_passport_guardian_v5.py
PIN=9fb576ae17a0c43d1b6de4f89c9a8fb31d4e7cc4
POLICY=deploy/nox_passport_autonomous_v12_11.json
PASSPORT_PIN=9072c8d721bf5872e76b45cccb4f6fc3d975af7d
for dir in "$ROOT" "$ROOT/state" "$ROOT/control_reports" "$REPO/.git"; do
  [[ -d "$dir" && ! -L "$dir" ]] || { echo HOLD_K1_NATIVE_ROOT; exit 75; }
done
[[ "$EUID" -eq 0 ]] || { echo HOLD_K1_OWNER_ROOT_REQUIRED; exit 75; }
[[ "$(git -C "$REPO" symbolic-ref --quiet --short HEAD)" == ops-activate ]] || {
 echo HOLD_K1_CONTROL_BRANCH_DRIFT; exit 75;
}
check_source() {
  local rel="$1" sha="$2"
  [[ -f "$REPO/$rel" && ! -L "$REPO/$rel" ]] || { echo HOLD_RELEASE_FILE_MISSING; exit 75; }
  [[ "$(git -C "$REPO" rev-parse --verify "HEAD:$rel")" == "$sha" ]] || { echo HOLD_SOURCE_PIN; exit 75; }
  [[ "$(git -C "$REPO" hash-object --no-filters "$REPO/$rel")" == "$sha" ]] || { echo HOLD_WORKTREE_PIN; exit 75; }
}
check_source "$REL" "$PIN"
check_source "$POLICY" "$PASSPORT_PIN"
for stop in STOP STOP_ALL stop.active stop_global NOX_STOP owner_stop.active; do
  [[ ! -e "$ROOT/state/$stop" && ! -L "$ROOT/state/$stop" && ! -e "$ROOT/$stop" && ! -L "$ROOT/$stop" ]] || {
    echo HOLD_OWNER_STOP_NOT_CLEARED; exit 75;
  }
done
timeout -k 5s 45s python3 -I -B "$REPO/$REL" --selftest
timeout -k 5s 100s python3 -I -B "$REPO/$REL" --audit
set +e
timeout -k 5s 160s python3 -I -B "$REPO/$REL" --install
RC=$?
set -e
echo "NOX_PASSPORT_V5_K1_INSTALL_RC=$RC"
echo "NOX_PASSPORT_V5_NATIVE_REPORT=$ROOT/control_reports/NOX_PASSPORT_V5_NATIVE.json"
if [[ "$RC" -eq 0 ]]; then
 echo NOX_K1_PASSPORT_GUARDIAN_INSTALL_ATTEMPTED_NOT_AUTO15_PRODUCTION_PASS
 exit 0
fi
echo HOLD_NATIVE_GUARDIAN_INSTALL_OR_UNKNOWN_EFFECT
exit 75
