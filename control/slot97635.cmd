#!/usr/bin/env bash
# NOX v12.10 EXPRESS reinstall: NO benchmark suites, NO OS reboot.
# Existing K1 poller is sole entry; source pins; no S03 or old weight deletion.
set -Eeuo pipefail
umask 077
R=/workspace/nox/control_repo
test -d "$R/.git" || { echo "HOLD_NO_K1_CHECKOUT"; exit 75; }
test -d /workspace/nox/state && test -d /workspace/nox/control_reports || { echo "HOLD_NO_NOX_STATE"; exit 75; }
check() {
  local name="$1" pin="$2"
  test -f "$R/$name" && test ! -L "$R/$name" || { echo "HOLD_SOURCE_NOT_REGULAR:$name"; exit 75; }
  test "$(git -C "$R" rev-parse --verify "HEAD:$name")" = "$pin" || { echo "HOLD_REPO_PIN:$name"; exit 75; }
  test "$(git -C "$R" hash-object --no-filters "$R/$name")" = "$pin" || { echo "HOLD_WORKTREE_PIN:$name"; exit 75; }
}
check deploy/nox_express_reinstall_v12_10.py d64a9cd15df726a3de8787eb4f5e98834c25ae99
check deploy/nox_express_reinstall_v12_10_manifest.json 12043252db105f515a01c1cf327aea90f392f627
check deploy/nox_supercode_v12_contract.json d8c0dce6d8be7173b8767b00b2b96c66a392f725
check deploy/nox_k1_native_boot_v12.py 57585ac6723bbf652f68a6769ebac64b697660ac
check deploy/nox_passport_runtime_v12_7.py 4c25fa09a690806edda3da42c82610199f00fbc2
check deploy/nox_auto15_native_megafleet_v12_8.py 313f798177fdb3c98781ccf0f1487635f52f4282
python3 - "$R/deploy/nox_express_reinstall_v12_10.py" <<'PY'
from pathlib import Path
import sys
compile(Path(sys.argv[1]).read_bytes(),sys.argv[1],"exec")
print("NOX_EXPRESS_V1210_SYNTAX_VALID_NO_TEST_SUITES",flush=True)
PY
echo "NOX_EXPRESS_V1210_K1_ATTEMPT=REARMED_20261207_PASSPORT_AND_OWNER_CHECK NO_OS_REBOOT=1 NO_OLD_WEIGHT_DELETE=1"
exec timeout -k 8s 710s python3 -I -B "$R/deploy/nox_express_reinstall_v12_10.py" --apply
