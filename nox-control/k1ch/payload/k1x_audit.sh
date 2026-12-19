#!/bin/bash
N=/workspace/nox
nice -n 19 python3 -I $N/state/lanes_repo/nox-control/k1ch/payload/k1x_audit.py 2>&1 | tail -8
F=$N/state/k1x_audit/audit_300.csv; wc -l $F; sha256sum $F | cut -c1-16
C=/etc/supervisor/conf.d/nox_drive_channel.conf
R=$(grep -o 'NOXCH_REMOTE="[^"]*"' $C | head -1 | cut -d'"' -f2); G=$(grep -o 'RCLONE_CONFIG="[^"]*"' $C | head -1 | cut -d'"' -f2)
[ -n "$R" ] && RCLONE_CONFIG=$G rclone copyto $F "${R}OUT/k1x_audit_300.csv" && echo "uploaded rc=$?"
