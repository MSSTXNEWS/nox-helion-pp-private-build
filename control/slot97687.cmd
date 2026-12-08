#!/usr/bin/env bash
# NOX K1 ModelPrint v17: Pareto HOT/WARM prefetch + exact-only COLD purge.
# Existing poller, Supervisor, OwnerPort, queue, GPU, COMBANK and S03 untouched.
set -Eeuo pipefail
umask 077
export GIT_TERMINAL_PROMPT=0
ROOT=/workspace/nox
REPO="$ROOT/control_repo"
REL=deploy/nox_v17_modelprint_pareto.py
BLOB=d4932b5409743d09e7ffc97ef18879dd78d74165
hold(){ echo "HOLD_NOX_MODELPRINT_V17_$1"; exit 75; }
[[ "$EUID" -eq 0 ]] || hold ROOT
for d in "$ROOT" "$ROOT/state" "$ROOT/control_reports" "$REPO/.git"; do
  [[ -d "$d" && ! -L "$d" ]] || hold K1_DIRECTORY
done
[[ "$(git -C "$REPO" symbolic-ref --quiet --short HEAD)" == ops-activate ]] || hold BRANCH
[[ -f "$REPO/$REL" && ! -L "$REPO/$REL" ]] || hold SOURCE
[[ "$(git -C "$REPO" rev-parse --verify "HEAD:$REL")" == "$BLOB" ]] || hold PIN
[[ "$(git -C "$REPO" hash-object --no-filters "$REPO/$REL")" == "$BLOB" ]] || hold WORKTREE
timeout -k 5s 45s python3 -I -B "$REPO/$REL" selftest
set +e
timeout -k 10s 95s python3 -I -B "$REPO/$REL" install
install_rc=$?
set -e
printf 'NOX_MODELPRINT_V17_INSTALL_EXIT=%s\n' "$install_rc"
echo NOX_MODELPRINT_V17_INSTALL_REPORT=/workspace/nox/control_reports/NOX_MODELPRINT_V17_NATIVE.json
if [ "$install_rc" -ne 0 ]; then
  echo NOX_MODELPRINT_V17_COLD_NOT_STARTED_INSTALL_HELD
  exit "$install_rc"
fi
# Explicit owner-approved COLD reclamation. Requires live idle owner proof,
# independent remote LFS SHA, no live use and restores-by-revision manifests.
# A HOLD here must not erase the successful source-install receipt.
set +e
timeout -k 10s 410s python3 -I -B "$REPO/$REL" prune-cold
cold_rc=$?
set -e
printf 'NOX_MODELPRINT_V17_COLD_EXIT=%s\n' "$cold_rc"
echo NOX_MODELPRINT_V17_COLD_REPORT=/workspace/nox/control_reports/NOX_MODELPRINT_V17_COLD.json
echo NOX_MODELPRINT_V17_SHA_VERIFIED_WEIGHTS_NE_MODEL_LOADED_OR_K1_TASK_ACCEPTED
exit 0
