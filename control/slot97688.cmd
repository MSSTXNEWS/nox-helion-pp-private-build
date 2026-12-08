#!/usr/bin/env bash
# NOX HELION K1 v18 — one native activation, 15 incumbent workers 24/7.
# This does not certify consciousness, task acceptance or production release.
set -Eeuo pipefail
umask 077
export GIT_TERMINAL_PROMPT=0
ROOT=/workspace/nox
REPO="$ROOT/control_repo"
REL=deploy/nox_v18_oneprint.py
BLOB=73522b095a2b8fa72efe32b41fca01c03f0ec4c3
hold(){ printf 'HOLD_NOX_V18_%s\n' "$1"; exit 75; }
[[ "$EUID" -eq 0 ]] || hold ROOT
for d in "$ROOT" "$ROOT/state" "$ROOT/control_reports" "$REPO/.git"; do
  [[ -d "$d" && ! -L "$d" ]] || hold K1_DIRECTORY
done
[[ "$(git -C "$REPO" symbolic-ref --quiet --short HEAD)" == ops-activate ]] || hold BRANCH
[[ -f "$REPO/$REL" && ! -L "$REPO/$REL" ]] || hold MISSING_SOURCE
[[ "$(git -C "$REPO" rev-parse --verify "HEAD:$REL")" == "$BLOB" ]] || hold SOURCE_SHA
[[ "$(git -C "$REPO" hash-object --no-filters "$REPO/$REL")" == "$BLOB" ]] || hold WORKTREE_SHA
timeout -k 5s 45s python3 -I -B "$REPO/$REL" selftest || hold SELFTEST
set +e
timeout -k 8s 740s python3 -I -B "$REPO/$REL" run
rc=$?
set -e
printf 'NOX_V18_ONEPRINT_NATIVE_RUN_EXIT=%s\n' "$rc"
echo NOX_V18_NATIVE_RECEIPT=/workspace/nox/control_reports/NOX_V18_ONEPRINT_NATIVE.json
echo NOX_V18_AUTO15_PID_NE_COMBANK_ACCEPTED_NE_CONSCIOUSNESS
# Audit never reissues or acknowledges an unknown effect.
set +e
timeout -k 5s 45s python3 -I -B "$REPO/$REL" audit
audit_rc=$?
set -e
printf 'NOX_V18_ONEPRINT_NATIVE_AUDIT_EXIT=%s\n' "$audit_rc"
exit "$rc"
