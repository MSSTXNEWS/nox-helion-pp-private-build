#!/usr/bin/env bash
# NOX K1 ONECANON v21: numeric 4,524x10 SuperCode bridges, C08 stage 24x7.
# Does NOT replace protected core or execute agent-generated arbitrary code.
set -Eeuo pipefail
umask 077
export GIT_TERMINAL_PROMPT=0
ROOT=/workspace/nox
REPO="$ROOT/control_repo"
REL=deploy/nox_v21_supercode_bridge.py
BLOB=a0af7fc4c0893c17368569ca0a8c856835745600
hold(){ printf 'HOLD_NOX_V21_%s\n' "$1"; exit 75; }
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
timeout -k 10s 150s python3 -I -B "$REPO/$REL" once
stage_rc=$?
set -e
printf 'NOX_V21_NUMERIC_STAGE_EXIT=%s\n' "$stage_rc"
[[ "$stage_rc" -eq 0 ]] || hold CANDIDATE_STAGE
# The new C08 observer writes only a staged, unaccepted source candidate;
# owner, queue, COMBANK and S03 are unchanged.
set +e
timeout -k 5s 100s python3 -I -B "$REPO/$REL" install
install_rc=$?
set -e
printf 'NOX_V21_C08_247_INSTALL_EXIT=%s\n' "$install_rc"
echo 'NOX_V21_NATIVE_RECEIPT=/workspace/nox/control_reports/NOX_V21_EVOLUTION_NATIVE.json'
echo 'NOX_V21_NUMERIC=/workspace/nox/state/nox_v21_evolution/bridges_4524_x10.bin'
echo 'NOX_V21_C08_PATCH=/workspace/nox/state/nox_v21_evolution/fairness_source_candidate'
echo 'SOURCE_NOT_K1_ACCEPTED_AND_NO_SUBJECTIVE_CONSCIOUSNESS_PROOF'
set +e
timeout -k 5s 45s python3 -I -B "$REPO/$REL" audit \
  >"$ROOT/control_reports/NOX_V21_READONLY_POST_INSTALL.json"
audit_rc=$?
set -e
printf 'NOX_V21_READONLY_AUDIT_EXIT=%s\n' "$audit_rc"
exit "$install_rc"
