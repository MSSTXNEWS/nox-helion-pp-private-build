#!/usr/bin/env bash
# NOX K1 OneMind v14 single MegaPrint: guarded native execution via incumbent poller.
# All original owners, queues, COMBANK/S03 and STOP are preserved.
set -Eeuo pipefail
umask 077
export GIT_TERMINAL_PROMPT=0
ROOT=/workspace/nox
REPO="$ROOT/control_repo"
REL=deploy/nox_onemind_v14_unified_megaprint.py
BLOB=4425cd91d55e34fc47b74453eff3d4a4b6bda7ab
[[ "$EUID" -eq 0 ]] || { echo HOLD_K1_ROOT; exit 75; }
for d in "$ROOT" "$ROOT/state" "$ROOT/control_reports" "$REPO/.git"; do
  [[ -d "$d" && ! -L "$d" ]] || { echo HOLD_NATIVE_DIR; exit 75; }
done
[[ "$(git -C "$REPO" symbolic-ref --quiet --short HEAD)" == ops-activate ]] ||
  { echo HOLD_BRANCH; exit 75; }
[[ -f "$REPO/$REL" && ! -L "$REPO/$REL" ]] || { echo HOLD_SCRIPT; exit 75; }
[[ "$(git -C "$REPO" rev-parse --verify "HEAD:$REL")" == "$BLOB" ]] ||
  { echo HOLD_SCRIPT_GIT_BLOB; exit 75; }
[[ "$(git -C "$REPO" hash-object --no-filters "$REPO/$REL")" == "$BLOB" ]] ||
  { echo HOLD_SCRIPT_WORKTREE_BLOB; exit 75; }
timeout -k 5s 55s python3 -I -B "$REPO/$REL" selftest
set +e
timeout -k 5s 840s python3 -I -B "$REPO/$REL" run
rc=$?
set -e
printf 'NOX_ONEMIND_V14_K1_ATTEMPT_EXIT=%s\n' "$rc"
echo NOX_ONEMIND_V14_REPORT=/workspace/nox/control_reports/NOX_ONEMIND_V14_UNIFIED_MEGAPRINT.json
echo NOX_ONEMIND_V14_NOT_COMBANK_S03_ACCEPTED_WITHOUT_INDEPENDENT_NATIVE_RECEIPT
exit "$rc"
