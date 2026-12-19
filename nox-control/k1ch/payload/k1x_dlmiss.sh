#!/bin/bash
N=/workspace/nox; D=$N/state/k1x_audit; P=$N/state/lanes_repo/nox-control/k1ch/payload
df=$(df -BG $N | tail -1 | awk '{print $4}' | tr -d G); [ "$df" -lt 30 ] && { echo "DISK_LOW $df"; exit 0; }
nice -n 19 python3 -I $P/k1x_audit.py 2>&1 | head -3
nohup nice -n 19 ionice -c3 python3 -I $P/k1x_dlmiss.py > $D/dlmiss.log 2>&1 &
echo started
