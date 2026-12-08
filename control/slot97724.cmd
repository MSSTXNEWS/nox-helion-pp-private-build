#!/usr/bin/env bash
# NOX HELION V23 -> K1 v24 ONEPRINT, pinned native orchestration.
# Full host/service reboot remains HOLD unless original OwnerPort, durable cursor,
# S03/COMBANK recovery and no active tasks are independently certified.
set -Eeuo pipefail
umask 077
export GIT_TERMINAL_PROMPT=0
ROOT=/workspace/nox
REPO="$ROOT/control_repo"
REL=deploy/nox_v24_onecanon_physical_restart.py
BLOB=f50fa4a6039fef365facbf3ea1f19164e4053290
hold(){ printf 'HOLD_NOX_V24_%s\n' "$1"; exit 75; }
[[ "$EUID" -eq 0 ]] || hold ROOT
for d in "$ROOT" "$ROOT/state" "$ROOT/control_reports" "$REPO/.git"; do
  [[ -d "$d" && ! -L "$d" ]] || hold K1_DIRECTORY
done
[[ "$(git -C "$REPO" symbolic-ref --quiet --short HEAD)" == ops-activate ]] || hold BRANCH
[[ -f "$REPO/$REL" && ! -L "$REPO/$REL" ]] || hold SOURCE
[[ "$(git -C "$REPO" rev-parse --verify "HEAD:$REL")" == "$BLOB" ]] || hold SOURCE_BLOB
[[ "$(git -C "$REPO" hash-object --no-filters "$REPO/$REL")" == "$BLOB" ]] || hold WORKTREE_BLOB
timeout -k 5s 35s python3 -I -B "$REPO/$REL" --selftest || hold SELFTEST
set +e
timeout -k 10s 795s python3 -I -B "$REPO/$REL" --apply
apply_rc=$?
set -e
printf 'NOX_V24_APPLY_RC=%s\n' "$apply_rc"
printf 'NOX_V24_NATIVE_REPORT=%s\n' "$ROOT/control_reports/NOX_V24_ONEPRINT_NATIVE.json"
set +e
timeout -k 5s 35s python3 -I -B "$REPO/$REL" --audit \
   > "$ROOT/control_reports/NOX_V24_POST_APPLY_AUDIT.json"
audit_rc=$?
timeout -k 5s 20s python3 -I -B "$REPO/$REL" --full-restart \
   > "$ROOT/control_reports/NOX_V24_FULL_RESTART_GUARD.json"
restart_rc=$?
set -e
printf 'NOX_V24_AUDIT_RC=%s FULL_RESTART_GUARD_RC=%s\n' "$audit_rc" "$restart_rc"
echo 'PID_OR_CI_NE_COMBANK_ACCEPTED; FULL_RESTART_REQUIRES_NATIVE_CURSOR_AND_OWNER_PROOF'
exit "$apply_rc"
