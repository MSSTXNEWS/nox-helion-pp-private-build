#!/bin/bash
N=/workspace/nox; S=$N/state/k1x_dl; P=$N/state/lanes_repo/nox-control/k1ch/payload
df -BG $N | tail -1 | awk '{print "free",$4}'
python3 - <<'PY'
import re
s=open('/workspace/nox/state/lanes_repo/nox-control/k1ch/payload/k1x_hfdl2.py').read()
s=re.sub(r"JOBS=\[.*?\]\nfor repo", "JOBS=[('nvidia/parakeet-tdt-0.6b-v3',r'^(?!.*\\.(png|jpg)$).*',6)]\nfor repo", s, flags=re.S)
s=s.replace("hf2_receipts","hf3_receipts").replace("hf2_done","hf3_done")
open('/tmp/k1x_hfdl3.py','w').write(s)
PY
nohup nice -n 19 ionice -c3 python3 -I /tmp/k1x_hfdl3.py > $S/hf3_run.log 2>&1 &
echo started
