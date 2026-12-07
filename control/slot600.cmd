#!/usr/bin/env bash
# NOX K1 MEGA-FAST V12: SINGLE ORIGINAL SOURCE-LOCKED ONEPASS
# Exact process-census -> clean exact duplicate -> adaptive DL100 worker -> final receipt.
# Existing poller/queue is the only control channel. Never touch S03/COMBANK/STOP.
set -Eeuo pipefail
umask 077
R=/workspace/nox/control_repo
test -d "$R/.git"
check() {
  local path="$1" pin="$2" actual tracked
  test -f "$R/$path" && test ! -L "$R/$path" || { echo "HOLD_MISSING:$path"; exit 75; }
  actual="$(git -C "$R" hash-object --no-filters "$R/$path")"
  tracked="$(git -C "$R" rev-parse "HEAD:$path")"
  test "$actual" = "$pin" && test "$tracked" = "$pin" ||
    { echo "HOLD_PIN_MISMATCH:$path"; exit 75; }
}
check deploy/nox_dl100_launch.sh 978240dda4948fe026b143f38b433ebf460c1763
check deploy/nox_dl100_exact_clean.py 44dd46da17a1d1c35f4a27f04a9b978332d4bcb1
check deploy/nox_dl100_worker_v12.py fa84d6a528c026c68ea039b5fa105b5c1debe2e8
check deploy/nox_k1_megafast_census_v12.py 64f8a4af0849477a215b064edaca4dd02d936253
check deploy/load_all_models.py 106a589e8836acdc2590a858858808a307d95ee3
check deploy/load_all_models.sh 5a8efbc9bf553770b180728bf92ee7a6539e3dc3
echo "NOX_MEGAFAST_SOURCE_LOCK=PASS CHANNEL_CAP=100 NATIVE_RESULTS=UNVERIFIED"
exec timeout -k 8s 280s bash "$R/deploy/nox_dl100_launch.sh"
