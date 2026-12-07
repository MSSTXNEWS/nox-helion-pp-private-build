#!/usr/bin/env bash
# NOX K1 one-shot immediate legacy deletion, owner opted out of backups.
# Existing poller only; never delete active registered models, S03, code or queue.
set -Eeuo pipefail
umask 077
R=/workspace/nox/control_repo
test -d "$R/.git" || { echo HOLD_NO_NATIVE_REPO; exit 75; }
test -d /workspace/nox/state && test -d /workspace/nox/control_reports || { echo HOLD_NO_K1_STATE; exit 75; }
check() {
  test -f "$R/$1" && test ! -L "$R/$1" || { echo "HOLD_FILE:$1"; exit 75; }
  test "$(git -C "$R" rev-parse --verify "HEAD:$1")" = "$2" || { echo "HOLD_GIT_PIN:$1"; exit 75; }
  test "$(git -C "$R" hash-object --no-filters "$R/$1")" = "$2" || { echo "HOLD_WORKTREE_PIN:$1"; exit 75; }
}
check deploy/nox_legacy_retire_v12_11.py 70b25eb2139f5a66ec1ebb69cdf3ca3f3674b50e
check deploy/model_map.json f45b6bed31d3008762f4539ae68acc06b62f465f
check deploy/nox_model_printpatch_manifest_v12_6.json 543550860e6293b9030b4d342f6dae8e5db4ac2f
timeout -k 3s 15s python3 -I -B "$R/deploy/nox_legacy_retire_v12_11.py" --selftest
echo "NOX_V1211_DELETE_OLD_K1_ATTEMPT=STARTING NO_BACKUP=1"
exec timeout -k 8s 260s python3 -I -B "$R/deploy/nox_legacy_retire_v12_11.py" --apply
