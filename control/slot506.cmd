#!/bin/bash
set -eu
umask 077

hold() {
  code=1
  if [ "$#" -gt 1 ]; then code="$2"; fi
  echo "NOX_SLOT506_HOLD $1"
  exit "$code"
}
command -v timeout >/dev/null 2>&1 || hold missing_timeout 69
bounded() { timeout --kill-after=1s 2s "$@"; }

host="$(bounded hostname 2>/dev/null | tr '[:upper:]' '[:lower:]')" || hold hostname_unavailable 64
[ "$host" = "c.62038702" ] || hold wrong_host 64
now="$(bounded date -u +%s 2>/dev/null)" || hold clock_unavailable 64
[ "$now" -lt 1796774400 ] || hold expired 75
bounded command -v python3 >/dev/null 2>&1 || hold missing_python3 69

R=/workspace/nox
REPO="$R/control_repo"
SCRIPT="$REPO/publish/09-ops/nox-fast90/queue_summary/queue_counts.py"
EXPECTED_BLOB=bf7ee912a1b01599b56ab4f02e925e8d20d60f46

test -d "$R" && test ! -L "$R" || hold no_workspace 78
test -d "$REPO" && test ! -L "$REPO" || hold no_control_repo 78
test ! -L "$R/state" || hold symlink_state_dir 78
test ! -L "$R/state/selfwork" || hold symlink_selfwork_dir 78
test -f "$SCRIPT" && test ! -L "$SCRIPT" || hold no_queue_counter 78

gitq() { bounded git -C "$REPO" "$@" 2>/dev/null; }
root="$(gitq rev-parse --show-toplevel)" || hold git_root_unavailable 78
[ "$root" = "$REPO" ] || hold wrong_checkout_path 78
branch="$(gitq branch --show-current)" || hold branch_unavailable 78
[ "$branch" = "ops-activate" ] || hold wrong_branch 78
tree_blob="$(gitq rev-parse HEAD:publish/09-ops/nox-fast90/queue_summary/queue_counts.py)" || hold source_not_in_head 78
[ "$tree_blob" = "$EXPECTED_BLOB" ] || hold source_tree_blob_mismatch 65
work_blob="$(gitq hash-object --no-filters -- publish/09-ops/nox-fast90/queue_summary/queue_counts.py)" || hold source_worktree_unavailable 78
[ "$work_blob" = "$EXPECTED_BLOB" ] || hold source_worktree_blob_mismatch 65

echo "NOX_SLOT506_READ_ONLY_QUEUE_COUNTS"
echo "host=$host branch=$branch source_blob=$EXPECTED_BLOB task_payloads_executed=0 queue_mutated=0"
exec timeout --kill-after=2s 10s python3 -I -S -B "$SCRIPT" --root "$R"
