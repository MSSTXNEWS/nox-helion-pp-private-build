#!/usr/bin/env bash
# NOX AUTO15 MEGAPATCH v13.3 / guarded native launch via incumbent K1 poller.
# User-authorized selective NOX service restart; NEVER host reboot or shadow owner.
set -Eeuo pipefail
umask 077
R=/workspace/nox/control_repo
P=deploy/nox_k1_megapatch_auto15_v13_3.py
pin() {
  test -f "$R/$1" && test ! -L "$R/$1" || { echo "HOLD_MISSING:$1"; exit 75; }
  test "$(git -C "$R" rev-parse --verify "HEAD:$1")" = "$2" || { echo "HOLD_TRACKED_SHA:$1"; exit 75; }
  test "$(git -C "$R" hash-object --no-filters "$R/$1")" = "$2" || { echo "HOLD_WORKTREE_SHA:$1"; exit 75; }
}
test -d "$R/.git" && test -d /workspace/nox/state && test -d /workspace/nox/control_reports || { echo HOLD_K1_NATIVE_ROOT; exit 75; }
pin "$P" "cfb7ff4766248fb5c5818f9c069adac148e2f68c"
pin deploy/nox_auto15_native_megafleet_v12_8.py 313f798177fdb3c98781ccf0f1487635f52f4282
pin deploy/nox_megarelease_v12_12.py 3ca458f2fd71d531863b0f641957b17be97a9616
pin deploy/nox_supercode_v12_contract.json d8c0dce6d8be7173b8767b00b2b96c66a392f725
python3 -I -B "$R/$P" --selftest
echo 'NOX_AUTO15_MEGA_V13_3_NATIVE_ATTEMPT=STARTING; NO_HOST_REBOOT; NO_S03_WRITE'
exec timeout -k 8s 780s python3 -I -B "$R/$P" --apply
