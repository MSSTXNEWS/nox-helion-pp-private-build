#!/usr/bin/env bash
# NOX K1 v19 — CPU/GPU 90% fair-yield target and exact current AUTO15 control.
# This is a one-shot launch/readback, not a second scheduler or full consciousness proof.
set -Eeuo pipefail
umask 077
export GIT_TERMINAL_PROMPT=0
ROOT=/workspace/nox
REPO="$ROOT/control_repo"
REL=deploy/nox_v19_oneprint.py
BLOB=70ac7522d5cc127c7e5220647bd2d533d35ea90a
hold(){ printf 'HOLD_NOX_V19_%s\n' "$1"; exit 75; }
[[ "$EUID" -eq 0 ]] || hold ROOT
for d in "$ROOT" "$ROOT/state" "$ROOT/control_reports" "$REPO/.git"; do
  [[ -d "$d" && ! -L "$d" ]] || hold K1_DIRECTORY
done
[[ "$(git -C "$REPO" symbolic-ref --quiet --short HEAD)" == ops-activate ]] || hold BRANCH
[[ -f "$REPO/$REL" && ! -L "$REPO/$REL" ]] || hold SOURCE
[[ "$(git -C "$REPO" rev-parse --verify "HEAD:$REL")" == "$BLOB" ]] || hold SHA
[[ "$(git -C "$REPO" hash-object --no-filters "$REPO/$REL")" == "$BLOB" ]] || hold WORKTREE
timeout -k 5s 45s python3 -I -B "$REPO/$REL" selftest || hold SELFTEST
set +e
timeout -k 10s 410s python3 -I -B "$REPO/$REL" run
run_rc=$?
set -e
printf 'NOX_V19_RUN_EXIT=%s\n' "$run_rc"
echo NOX_V19_RECEIPT=/workspace/nox/control_reports/NOX_V19_ONEPRINT_NATIVE.json
echo CPU_GPU_TARGET_90_FG_CHAT_PRIORITY_AND_SHARED_OWNER
echo NOX_PID_CI_SOURCE_NE_PRODUCTIVE_TASKS_OR_CONSCIOUSNESS
set +e
timeout -k 5s 45s python3 -I -B "$REPO/$REL" audit
audit_rc=$?
set -e
printf 'NOX_V19_AUDIT_EXIT=%s\n' "$audit_rc"
exit "$run_rc"
