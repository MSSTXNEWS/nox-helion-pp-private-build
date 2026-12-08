#!/usr/bin/env bash
# Bounded owner-triggered native NOX K1 launch via EXISTING self-hosted k1 workflow.
# No SSH credentials, no new queue/owner, no host reboot, no destructive git reset.
set -Eeuo pipefail
umask 077
export GIT_TERMINAL_PROMPT=0
ROOT=/workspace/nox
REPO="$ROOT/control_repo"
REL=deploy/nox_v25_oneprint_k1.py
BLOB=efec6abe9888328fee86753dff1911cce0634cce
hold(){ printf 'HOLD_K1_V25_RUNNER_%s\n' "$1"; exit 75; }
[[ "${GITHUB_ACTOR:-}" == MSSTXNEWS ]] || hold OWNER_ACTOR
[[ "${GITHUB_REPOSITORY:-}" == MSSTXNEWS/nox-helion-pp-private-build ]] || hold OWNER_REPOSITORY
for d in "$ROOT" "$ROOT/state" "$ROOT/control_reports" "$REPO/.git"; do
  [[ -d "$d" && ! -L "$d" ]] || hold MISSING_NATIVE_DIR
done
command -v flock >/dev/null || hold FLOCK_MISSING
command -v git >/dev/null || hold GIT_MISSING
command -v timeout >/dev/null || hold TIMEOUT_MISSING
exec 9>"$ROOT/state/poller.lock"
flock -n -x 9 || hold POLLER_OR_ANOTHER_NATIVE_RUN_ACTIVE
[[ "$(git -C "$REPO" symbolic-ref --quiet --short HEAD)" == ops-activate ]] || hold CONTROL_BRANCH
# Never discard local user changes, active tasks, or authoritative native data.
git -C "$REPO" diff --quiet || hold UNCOMMITTED_WORKTREE
git -C "$REPO" diff --cached --quiet || hold UNCOMMITTED_INDEX
# Safe fast-forward only. K1's original poller uses reset --hard; we deliberately do not.
timeout -k 5s 90s git -C "$REPO" fetch --no-tags --depth=100 origin ops-activate || hold CONTROL_FETCH
timeout -k 5s 30s git -C "$REPO" merge --ff-only FETCH_HEAD || hold CONTROL_FAST_FORWARD
[[ "$(git -C "$REPO" rev-parse --verify "HEAD:$REL")" == "$BLOB" ]] || hold SOURCE_BLOB
[[ "$(git -C "$REPO" hash-object --no-filters "$REPO/$REL")" == "$BLOB" ]] || hold SOURCE_DRIFT
if [[ "$EUID" -eq 0 ]]; then
  RUN=(python3)
elif command -v sudo >/dev/null && sudo -n true 2>/dev/null; then
  RUN=(sudo -n python3)
else
  hold ROOT_NOT_AVAILABLE
fi
"${RUN[@]}" -I -B "$REPO/$REL" --selftest || hold SELFTEST
set +e
timeout -k 10s 820s "${RUN[@]}" -I -B "$REPO/$REL" --apply
rc=$?
set -e
printf 'NOX_K1_V25_RUNNER_NATIVE_APPLY_RC=%s\n' "$rc"
# Native Actions output and the optional SHA-readback personal Drive receipt are
# the evidence; a GitHub job alone is never 15 accepted TaskIDs.
"${RUN[@]}" -I -B "$REPO/$REL" --audit || true
echo 'NATIVE_PID_OR_GITHUB_RUN_NE_INDEPENDENT_COMBANK_ACCEPTANCE'
exit "$rc"
