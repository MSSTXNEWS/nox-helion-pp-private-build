#!/usr/bin/env bash
# NOX K1 NATIVE BOOT v12.4 — actual bounded startup through incumbent poller.
# G0-A/B/C + registered G1/G2 only. G3-G5 without native owner/CAS: HOLD.
# Never manufacture AUTO15 worker IDs or COMBANK acceptance.
set -Eeuo pipefail
umask 077
R=/workspace/nox/control_repo
test -d "$R/.git"
check() {
  path="$1"; pin="$2"
  test -f "$R/$path" && test ! -L "$R/$path" || { echo "HOLD_MISSING:$path"; exit 75; }
  actual="$(git -C "$R" hash-object --no-filters "$R/$path")"
  tracked="$(git -C "$R" rev-parse --verify "HEAD:$path")"
  test "$actual" = "$pin" && test "$tracked" = "$pin" ||
    { echo "HOLD_SOURCE_DRIFT:$path"; exit 75; }
}
check deploy/nox_k1_native_boot_v12.py 9b94c72480dea529f101d29741b2adb80cfb2458
check deploy/nox_autonomic_micro_v12.py b266642e725b5f4fd01785139354cb3bade459dd
check deploy/nox_autonomic_full_boot_v12.json 36a7ac74648511150fdaaf07ac5c538357bbea4b
check deploy/nox_k1_megafast_census_v12.py 64f8a4af0849477a215b064edaca4dd02d936253
check deploy/nox_metacognition_v12.py 9e3dac90faced175843796863d0bbc0834680410
check deploy/nox_lymph_daemon.py aad9175bd63f8a02f7ed5aa8aa825e113e645abd
python3 - "$R/deploy/nox_k1_native_boot_v12.py" "$R/deploy/nox_autonomic_micro_v12.py" <<'PY'
from pathlib import Path
import sys
for file in sys.argv[1:]:
    compile(Path(file).read_bytes(), file, "exec")
print("NOX_K1_NATIVE_BOOT_SYNTAX=PASS")
PY
echo "NOX_K1_NATIVE_BOOT_SOURCE_LOCK=PASS CHANNEL=INCUMBENT_POLLER"
exec timeout -k 8s 280s python3 -B "$R/deploy/nox_k1_native_boot_v12.py" --once
