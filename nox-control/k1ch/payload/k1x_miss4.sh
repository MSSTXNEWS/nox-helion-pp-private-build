#!/bin/bash
D=/workspace/nox/state/k1x_audit
python3 - <<'PY'
import json
m=json.load(open('/workspace/nox/state/k1x_audit/missing.json'))
print(len(m)); print(' | '.join('%s %s %s'%(x[0],x[1][:20],x[2][:3]) for x in m))
PY
awk -F'\t' '$6!=0{print $1,$3,substr($7,1,40)}' $D/dlmiss_receipts.tsv | head -12
