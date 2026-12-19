#!/bin/bash
N=/workspace/nox
echo "== registry"; ls $N/features 2>/dev/null | head -20; find $N -maxdepth 4 \( -name "build_registry*" -o -name "REGISTRY.json" -o -name "consilium_flag.json" \) -not -path "*/node_modules/*" 2>/dev/null | head
echo "== svod"; find $N/models/svod $N/models/judge -maxdepth 3 -type f 2>/dev/null | xargs ls -la 2>/dev/null | awk '{print $5,$9}' | head -20
ls $N/models/svod/* 2>/dev/null | head
echo "== status"; bash $N/state/lanes_repo/nox-control/k1ch/payload/k1x_status.sh 2>&1 | head -c 2800
