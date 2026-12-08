#!/usr/bin/env bash
# NOX HELION Passport v12.12: only stage an immutable source candidate
# through the incumbent K1 poller. Do not start a second owner/queue/guardian.
# Source CI/passport staging is NOT a native AUTO15/COMBANK acceptance.
set -Eeuo pipefail
umask 077
export GIT_TERMINAL_PROMPT=0
ROOT=/workspace/nox
REPO="$ROOT/control_repo"
ENGINE="deploy/nox_passport_deliver_v12_12.py"
ENGINE_PIN="319c62ed196f2f9151aa11b32685ff67cb4a8966"
PASSPORT="deploy/nox_passport_integrated_v12_12.json"
PASSPORT_PIN="3b751e0a30b7d9a390ef09237cb97432b5e1dc93"
for dir in "$ROOT" "$ROOT/state" "$ROOT/control_reports" "$REPO/.git"; do
  [[ -d "$dir" && ! -L "$dir" ]] || { echo HOLD_K1_NATIVE_ROOT; exit 75; }
done
[[ "$EUID" -eq 0 ]] || { echo HOLD_K1_ROOT_REQUIRED; exit 75; }
[[ "$(git -C "$REPO" symbolic-ref --quiet --short HEAD)" == ops-activate ]] || {
  echo HOLD_CONTROL_BRANCH; exit 75;
}
verify_blob() {
  local rel="$1" pin="$2"
  [[ -f "$REPO/$rel" && ! -L "$REPO/$rel" ]] || { echo HOLD_SOURCE_NOT_REGULAR; exit 75; }
  [[ "$(git -C "$REPO" rev-parse --verify "HEAD:$rel")" == "$pin" ]] || {
    echo HOLD_SOURCE_COMMIT_PIN; exit 75;
  }
  [[ "$(git -C "$REPO" hash-object --no-filters "$REPO/$rel")" == "$pin" ]] || {
    echo HOLD_SOURCE_WORKTREE_PIN; exit 75;
  }
}
verify_blob "$ENGINE" "$ENGINE_PIN"
verify_blob "$PASSPORT" "$PASSPORT_PIN"
timeout -k 5s 45s python3 -I -B "$REPO/$ENGINE" --selftest
timeout -k 5s 90s python3 -I -B "$REPO/$ENGINE" --audit
set +e
timeout -k 5s 100s python3 -I -B "$REPO/$ENGINE" --stage
STATUS=$?
set -e
echo "NOX_PASSPORT_V12_12_STAGE_EXIT=$STATUS"
echo "NOX_PASSPORT_V12_12_NATIVE_RECEIPT=$ROOT/control_reports/NOX_PASSPORT_V12_12_DELIVERY.json"
if [[ "$STATUS" -eq 0 ]]; then
  echo NOX_PASSPORT_CANDIDATE_STAGED_NOT_ACTIVATED_NO_AUTO15_PASS
  exit 0
fi
echo HOLD_NATIVE_PASSPORT_DELIVERY_UNKNOWN_NO_REPLAY
exit 75
