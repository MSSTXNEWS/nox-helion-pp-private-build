#!/bin/bash
D=/workspace/nox/state/k1x_audit
python3 - <<'PY'
import json,csv
m=json.load(open('/workspace/nox/state/k1x_audit/missing.json'))
for x in m: print(x[0],x[1][:26],x[2] or '-',x[3][:8],x[4][:5])
PY
echo; awk -F'\t' '$6!=0{print $1,$3,substr($7,1,60)}' $D/dlmiss_receipts.tsv | head -20
