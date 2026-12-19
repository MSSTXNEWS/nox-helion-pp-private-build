#!/bin/bash
N=/workspace/nox
echo "== flock holder via /proc/locks"; I=$(stat -c %i $N/state/nox_manager/fast_backends.lock); grep ":$I " /proc/locks | head -3; for p in $(grep ":$I " /proc/locks | awk '{print $5}' | sort -u); do ps -o pid,ppid,etimes,args -p $p | cut -c1-220; done
echo "== T5"; head -c 1200 $N/state/calibration.json; echo; wc -l $N/brain/BRAIN/m_core/calibration.py; grep -rIl "brier" $N/brain $N/ops $N/organs $N/state --include=*.py --include=*.json -s 2>/dev/null | head -8
echo "== ttl30"; grep -rIn "ttl.*30\|swap_ttl\|SWAP_TTL" $N/swap/*.yaml $N/ops/*swap* $N/organs 2>/dev/null | head -8 | cut -c1-200; ls $N/swap | head -20
echo "== scaler ready_work src"; S=$(grep -rIl "NO_READY_WORK" $N/ops $N/organs $N/brain --include=*.py -s 2>/dev/null | head -2); echo "$S"; for f in $S; do grep -n "ready_work\|def .*ready" $f | head -14 | cut -c1-200; done
