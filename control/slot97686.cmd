#!/usr/bin/env bash
# NOX K1 OneMind v16: real C08 sandbox candidate + guarded AUTO15 existing.
# Existing poller executes this once; no duplicate owner/queue/COMBANK/S03.
set -Eeuo pipefail
umask 077
export GIT_TERMINAL_PROMPT=0
ROOT=/workspace/nox
REPO="$ROOT/control_repo"
REL=deploy/nox_onemind_v16_selfcompletion.py
BLOB=14489148532e79771dba7047027b04b6d87e41be
hold(){ echo "HOLD_NOX_V16_$1"; exit 75; }
[[ "$EUID" -eq 0 ]] || hold ROOT
for d in "$ROOT" "$ROOT/state" "$ROOT/control_reports" "$REPO/.git"; do
  [[ -d "$d" && ! -L "$d" ]] || hold K1_DIRECTORY
done
[[ "$(git -C "$REPO" symbolic-ref --quiet --short HEAD)" == ops-activate ]] || hold BRANCH
[[ -f "$REPO/$REL" && ! -L "$REPO/$REL" ]] || hold SOURCE
[[ "$(git -C "$REPO" rev-parse --verify "HEAD:$REL")" == "$BLOB" ]] || hold PIN
[[ "$(git -C "$REPO" hash-object --no-filters "$REPO/$REL")" == "$BLOB" ]] || hold SOURCE_DRIFT
timeout -k 5s 60s python3 -I -B "$REPO/$REL" selftest
set +e
timeout -k 10s 990s python3 -I -B "$REPO/$REL" run
rc=$?
set -e
printf 'NOX_ONEMIND_V16_NATIVE_ATTEMPT_EXIT=%s\n' "$rc"
echo NOX_ONEMIND_V16_REPORT=/workspace/nox/control_reports/NOX_ONEMIND_V16_NATIVE.json
echo NOX_ONEMIND_V16_SOURCE_CANDIDATE_CI_NE_NATIVE_ACCEPTANCE
exit "$rc"
