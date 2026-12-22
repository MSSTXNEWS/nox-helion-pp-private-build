#!/bin/bash
cd /workspace/nox || exit 1
du -sh services organs agent ops bin 2>/dev/null | tr '\n' ' '; echo
for d in organs/generated/canon_v*; do echo "$d $(ls $d | grep -c '\.py$')"; done
for d in v119 v123 v125; do f=$(ls organs/generated/canon_$d/*.py | grep -v registry | shuf -n1 --random-source=<(yes)); echo "=== $f"; head -c 1400 "$f"; echo; done
echo "=== index"; head -c 900 organs/generated/canon_v126/v126_master_index.json; echo
ls canon | head -30
