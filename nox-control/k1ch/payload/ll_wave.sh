#!/bin/bash
S="$(cd "$(dirname "$0")" && pwd)/live_loop"; H=/workspace/nox/staging/live_loop; export PYTHONDONTWRITEBYTECODE=1
for f in swarm_selfwrite.py leader_activate.sh; do cmp -s "$S/$f" "$H/$f" || cp "$S/$f" "$H/$f"; done
(cd $H && sha256sum swarm_selfwrite.py leader_activate.sh)
timeout 290 nice -n 5 python3 -I -B $H/swarm_selfwrite.py --staging-test --only PKG-body-age 2>&1 | tail -c 5000
cat /workspace/nox/staging/selfwrite/PKG-body-age/candidate.py 2>/dev/null | head -30
