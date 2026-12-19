#!/bin/bash
N=/workspace/nox; D=$N/state/k1x_audit; P=$N/state/lanes_repo/nox-control/k1ch/payload
cat $D/dlmiss_done 2>/dev/null; awk -F'\t' '{print $6}' $D/dlmiss_receipts.tsv 2>/dev/null | sort | uniq -c | tr '\n' ' '; echo
awk -F'\t' '$6!=0' $D/dlmiss_receipts.tsv 2>/dev/null | cut -c1-140 | head -14
nice -n 19 python3 -I $P/k1x_audit.py 2>&1 | head -3
C=/etc/supervisor/conf.d/nox_drive_channel.conf; R=$(grep -o 'NOXCH_REMOTE="[^"]*"' $C | head -1 | cut -d'"' -f2); G=$(grep -o 'RCLONE_CONFIG="[^"]*"' $C | head -1 | cut -d'"' -f2)
RCLONE_CONFIG=$G rclone copyto $D/audit_300.csv "${R}OUT/k1x_audit_300_after.csv" 2>/dev/null && echo uploaded
python3 - <<'PY'
import json; m=json.load(open('/workspace/nox/state/k1x_audit/missing.json'))
print([ (x[0],x[1][:22],x[4][:6]) for x in m if x[2] in ('none','HF','git/статика')][:40])
PY
df -h $N | tail -1
