#!/bin/bash
N=/workspace/nox; S=$N/state/k1l; D=$N/state/k1x_build
df -BG $N | tail -1 | awk '{print "free",$4}'
echo "== dl receipts"; cut -c1-230 $S/receipts.tsv 2>/dev/null | tail -30
echo "== pip"; cat $S/pip_receipts.tsv $S/bin_receipts.tsv $S/npm_receipts.tsv 2>/dev/null | cut -c1-160
echo "== build"; cat $D/ik_l.status $D/sd_l.status 2>/dev/null; tail -3 $D/ik_l.log | cut -c1-200; grep -m3 -E "CMake Error|error:" $D/ik_l.log $D/sd_l.log | cut -c1-250
ls $N/build_k1x/ik_llama.cpp/build_l/bin 2>/dev/null | head -5
pgrep -af "k1l_hfdl|cmake|ninja|pip install" | head -5 | cut -c1-150
