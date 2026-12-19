#!/bin/bash
N=/workspace/nox; S=$N/state/k1x_dl; P=$N/state/lanes_repo/nox-control/k1ch/payload
df -BG $N | tail -1 | awk '{print "free",$4}'
nohup nice -n 19 ionice -c3 python3 -I $P/k1x_dl4.py > $S/dl4_run.log 2>&1 &
echo started
