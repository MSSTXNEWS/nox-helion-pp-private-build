#!/usr/bin/env bash
# NOX K1 2026-12-07 native v13.4 megafinish via incumbent poller.
# Owner-gated 15 workers + selective five-core restart; never OS/S03/GPU reboot.
set -Eeuo pipefail
umask 077
R=/workspace/nox/control_repo
test -d "$R/.git" || { echo HOLD_NO_NATIVE_CHECKOUT; exit 75; }
test -d /workspace/nox/state && test -d /workspace/nox/control_reports || { echo HOLD_NO_NATIVE_STATE; exit 75; }
pin() {
  test -f "$R/$1" && test ! -L "$R/$1" || { echo "HOLD_SOURCE:$1"; exit 75; }
  test "$(git -C "$R" rev-parse --verify "HEAD:$1")" = "$2" || { echo "HOLD_GIT_PIN:$1"; exit 75; }
  test "$(git -C "$R" hash-object --no-filters "$R/$1")" = "$2" || { echo "HOLD_DIRTY_SOURCE:$1"; exit 75; }
}
pin "deploy/nox_megafinish_v13_4.py" "ff7dfc7768886f61ddfdf0f6f5fee3a5f5b8d0c0"
pin "deploy/nox_k1_megapatch_auto15_v13_3.py" "cfb7ff4766248fb5c5818f9c069adac148e2f68c"
pin "deploy/nox_auto15_native_megafleet_v12_8.py" "313f798177fdb3c98781ccf0f1487635f52f4282"
pin "deploy/nox_megarelease_v12_12.py" "3ca458f2fd71d531863b0f641957b17be97a9616"
pin "deploy/nox_supercode_v12_contract.json" "d8c0dce6d8be7173b8767b00b2b96c66a392f725"
pin "deploy/nox_autonomy_audit_v12_11.py" "b2c4bd026d1a1ce3af294960ae3e03ab10ed76e9"
pin "deploy/nox_global_cleanup_v13_3.py" "5b4cbba7209991dcb756770f1feabf1e2745472e"
pin "deploy/model_map.json" "f45b6bed31d3008762f4539ae68acc06b62f465f"
timeout -k 2s 20s python3 -I -B "$R/deploy/nox_megafinish_v13_4.py" --selftest
echo "NOX_V13_4_K1_GUARDED_CORE_RESTART_AUTO15=STARTING; NO_OS_REBOOT; NO_S03_WRITE; NO_WEIGHT_DELETE"
exec timeout -k 8s 780s python3 -I -B "$R/deploy/nox_megafinish_v13_4.py" --apply
