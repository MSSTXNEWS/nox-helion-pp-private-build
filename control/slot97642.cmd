#!/usr/bin/env bash
# NOX K1 stage 3: safe automatic NOX service activation and limited restart.
# Existing poller, single queue/owner/S03; no Linux reboot and no backups.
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
check deploy/nox_no_backup_autostart_v12_11.py 0c51606e09bc20d7485b8afc54d652a43267334a
check deploy/nox_k1_native_boot_v12.py 57585ac6723bbf652f68a6769ebac64b697660ac
check deploy/nox_auto15_native_megafleet_v12_8.py 313f798177fdb3c98781ccf0f1487635f52f4282
check deploy/nox_autonomic_full_boot_v12.json 36a7ac74648511150fdaaf07ac5c538357bbea4b
python3 - "$R/deploy/nox_no_backup_autostart_v12_11.py" <<'PY'
from pathlib import Path
import sys
compile(Path(sys.argv[1]).read_bytes(),sys.argv[1],"exec")
print("NOX_AUTOSTART_SOURCE_SYNTAX_PASS_NO_LIVE_EXECUTION")
PY
echo "NOX_V1211_G0_G2_AUTOBOOT_AND_NATIVE_OWNER_CHECK=STARTING NO_BACKUP=1"
exec timeout -k 8s 525s python3 -I -B "$R/deploy/nox_no_backup_autostart_v12_11.py" --apply
