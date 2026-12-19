#!/bin/bash
N=/workspace/nox; S=$N/state/k1l; D=$N/state/k1x_build
df -BG $N | tail -1 | awk '{print "free",$4}'
echo "== dl2"; grep -vE "rc=22" $S/receipts.tsv | grep -E "minicheck-w|ace-step|qwen-image|qwen25vl" | cut -c1-200 | tail -25
echo "== pip/bin"; tail -8 $S/pip_receipts.tsv | cut -c1-140; cat $S/bin_receipts.tsv $S/npm_receipts.tsv 2>/dev/null | cut -c1-200
echo "== build"; cat $D/ik_l.status $D/sd_l.status 2>/dev/null; tail -2 $D/ik_l.log | cut -c1-160; tail -3 $D/sd_l.log 2>/dev/null | cut -c1-200; grep -m3 -E "CMake Error|error:" $D/sd_l.log | cut -c1-200
pgrep -af "k1l_hfdl|ninja|pip install" | cut -c1-120 | head -4
