#!/usr/bin/env bash
# NOX K1 DL100: one-shot model download + exact-duplicate cleanup.
# First-party code; do not print secrets. New slot never restarts model services.
set -Eeuo pipefail
R=/workspace/nox/control_repo
test -d "$R/.git"
check() {
  path="$1"; pin="$2"
  test -f "$R/$path" && test ! -L "$R/$path"
  actual="$(git -C "$R" hash-object --no-filters "$R/$path")"
  tracked="$(git -C "$R" rev-parse "HEAD:$path")"
  test "$actual" = "$pin" && test "$tracked" = "$pin" || { echo "NOX_DL100=HOLD_PIN_MISMATCH $path"; exit 75; }
}
check deploy/nox_dl100_launch.sh be32bbb01b04ce1ceae2ec3a51a2ea9f230aa72f
check deploy/nox_dl100_exact_clean.py abb669aae25e7f28576b17d3f1bb92aba9409409
check deploy/load_all_models.py 23f2e4df19acccde1038c3ac9b83c4e88059f0a5
echo "NOX_DL100_CODE_PIN_OK=1"
exec timeout -k 8s 280s bash "$R/deploy/nox_dl100_launch.sh"
