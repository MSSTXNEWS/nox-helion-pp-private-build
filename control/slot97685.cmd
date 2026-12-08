#!/usr/bin/env bash
# NOX K1 OneMind v15 guarded MegaPrint, native poller existing channel.
# 15 AUTO, seven C05 gates, typed IR, council waves, vibe-code, sworn,
# pixel/Bezier photo contracts and source-only physical acceptance.
set -Eeuo pipefail
umask 077
export GIT_TERMINAL_PROMPT=0
ROOT=/workspace/nox
REPO="$ROOT/control_repo"
REL=deploy/nox_onemind_v15_unified_megaprint.py
BLOB=2dde740462246409319ba86f51fd535740a351a6
hold(){ echo "HOLD_NOX_V15_$1"; exit 75; }
[[ "$EUID" -eq 0 ]] || hold ROOT
for d in "$ROOT" "$ROOT/state" "$ROOT/control_reports" "$REPO/.git"; do
  [[ -d "$d" && ! -L "$d" ]] || hold NATIVE_DIRECTORY
done
[[ "$(git -C "$REPO" symbolic-ref --quiet --short HEAD)" == ops-activate ]] || hold BRANCH
[[ -f "$REPO/$REL" && ! -L "$REPO/$REL" ]] || hold SCRIPT
[[ "$(git -C "$REPO" rev-parse --verify "HEAD:$REL")" == "$BLOB" ]] || hold SOURCE_SHA
[[ "$(git -C "$REPO" hash-object --no-filters "$REPO/$REL")" == "$BLOB" ]] || hold WORKTREE_SHA
timeout -k 5s 70s python3 -I -B "$REPO/$REL" selftest
set +e
timeout -k 10s 960s python3 -I -B "$REPO/$REL" run
rc=$?
set -e
printf 'NOX_ONEMIND_V15_K1_ATTEMPT_EXIT=%s\n' "$rc"
echo NOX_ONEMIND_V15_REPORT=/workspace/nox/control_reports/NOX_ONEMIND_V15_UNIFIED_MEGAPRINT.json
echo NOX_V15_SOURCE_AND_NATIVE_STAGE_DO_NOT_EQUAL_REAL_TASK_ACCEPTANCE
exit "$rc"
