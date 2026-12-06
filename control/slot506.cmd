#!/usr/bin/env bash
set -euo pipefail
umask 077

ROOT=/workspace/nox
REPO="$ROOT/control_repo"
REL=publish/09-ops/nox-fast90/queue_summary/queue_counts.py
SCRIPT="$REPO/$REL"
PIN=bf7ee912a1b01599b56ab4f02e925e8d20d60f46

hold() {
  printf '{"schema":"nox.queue.poller.v1","result":"HOLD","reason":"%s"}\n' "$1" >&2
  exit 2
}

[ -x /usr/bin/timeout ] || hold timeout_unavailable
expected_host="$(/usr/bin/printenv NOX_POLL_EXPECTED_HOSTNAME 2>/dev/null || true)"
actual_host="$(/usr/bin/timeout --kill-after=1s 2s /usr/bin/hostname -f 2>/dev/null || /usr/bin/timeout --kill-after=1s 2s /usr/bin/hostname 2>/dev/null || true)"
[ -n "$expected_host" ] && [ "$actual_host" = "$expected_host" ] || hold host_not_pinned

[ -d "$ROOT" ] && [ ! -L "$ROOT" ] || hold root_invalid
[ -d "$ROOT/state" ] && [ ! -L "$ROOT/state" ] || hold state_path_invalid
[ -d "$ROOT/state/selfwork" ] && [ ! -L "$ROOT/state/selfwork" ] || hold selfwork_path_invalid
[ -d "$REPO" ] && [ ! -L "$REPO" ] || hold repo_path_invalid
for path in "$REPO/publish" "$REPO/publish/09-ops" "$REPO/publish/09-ops/nox-fast90" "$REPO/publish/09-ops/nox-fast90/queue_summary" "$SCRIPT"; do
  [ ! -L "$path" ] || hold symlink_path
done

gitq() { /usr/bin/timeout --kill-after=1s 2s /usr/bin/git -C "$REPO" "$@" 2>/dev/null; }
top="$(gitq rev-parse --show-toplevel)" || hold repo_unavailable
[ "$top" = "$REPO" ] || hold wrong_repo_root
remote="$(gitq remote get-url origin)" || hold remote_missing
case "$remote" in
  https://github.com/MSSTXNEWS/nox-helion-pp-private-build.git|https://github.com/MSSTXNEWS/nox-helion-pp-private-build|git@github.com:MSSTXNEWS/nox-helion-pp-private-build.git|ssh://git@github.com/MSSTXNEWS/nox-helion-pp-private-build.git) ;;
  *) hold wrong_remote ;;
esac
branch="$(gitq symbolic-ref --quiet --short HEAD)" || hold detached_head
[ "$branch" = "ops-activate" ] || hold wrong_branch

[ -f "$SCRIPT" ] || hold script_missing
committed="$(gitq rev-parse --verify "HEAD:$REL")" || hold blob_missing
[ "$committed" = "$PIN" ] || hold committed_blob_mismatch
working="$(gitq hash-object --no-filters -- "$REL")" || hold worktree_unreadable
[ "$working" = "$PIN" ] || hold working_blob_mismatch
[ -x /usr/bin/python3 ] || hold python_unavailable

echo "NOX_SLOT506_READ_ONLY_QUEUE_COUNTS"
echo "host=$actual_host branch=$branch source_blob=$PIN task_payloads_executed=0 queue_mutated=0"
exec /usr/bin/timeout --kill-after=2s 10s /usr/bin/python3 -I -S -B "$SCRIPT" --root "$ROOT"
