#!/usr/bin/env bash
# NOX HELION ONECANON v20 — one-print K1 guarded activation.
# One existing Supervisor/OwnerPort/TaskAdmin/COMBANK/S03; NO purge or mass restart.
set -Eeuo pipefail
umask 077
export GIT_TERMINAL_PROMPT=0
ROOT=/workspace/nox
REPO="$ROOT/control_repo"
REL=deploy/nox_v20_onecanon.py
BLOB=571f887fefa081ec12ff32aacd6898dfdea9403a
hold(){ printf 'HOLD_NOX_V20_%s\n' "$1"; exit 75; }
[[ "$EUID" -eq 0 ]] || hold ROOT
for d in "$ROOT" "$ROOT/state" "$ROOT/control_reports" "$REPO/.git"; do
  [[ -d "$d" && ! -L "$d" ]] || hold K1_DIRECTORY
done
[[ "$(git -C "$REPO" symbolic-ref --quiet --short HEAD)" == ops-activate ]] || hold BRANCH
[[ -f "$REPO/$REL" && ! -L "$REPO/$REL" ]] || hold SOURCE
[[ "$(git -C "$REPO" rev-parse --verify "HEAD:$REL")" == "$BLOB" ]] || hold SHA
[[ "$(git -C "$REPO" hash-object --no-filters "$REPO/$REL")" == "$BLOB" ]] || hold WORKTREE
timeout -k 5s 50s python3 -I -B "$REPO/$REL" selftest || hold SELFTEST
set +e
timeout -k 10s 820s python3 -I -B "$REPO/$REL" apply
run_rc=$?
set -e
printf 'NOX_V20_APPLY_EXIT=%s\n' "$run_rc"
echo 'NOX_V20_NATIVE_RECEIPT=/workspace/nox/control_reports/NOX_V20_ONECANON_NATIVE.json'
echo 'NOX_V20_PRIVATE_DRIVE_RECEIPT_ONLY_WHEN_PREAPPROVED_RCLONE_OAUTH_AND_READBACK'
echo 'NOX_V20_CI_NE_NATIVE_15_TASKS_AND_NO_CONSCIOUSNESS_PROOF'
set +e
timeout -k 5s 50s python3 -I -B "$REPO/$REL" audit \
  >"$ROOT/control_reports/NOX_V20_POST_APPLY_LOCAL_AUDIT.json"
audit_rc=$?
set -e
printf 'NOX_V20_AUDIT_EXIT=%s\n' "$audit_rc"
exit "$run_rc"
