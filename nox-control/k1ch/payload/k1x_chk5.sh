#!/bin/bash
S=/workspace/nox/state/k1x_dl; N=/workspace/nox
echo "== hf2"; cat $S/hf2_receipts.tsv 2>/dev/null | cut -c1-170
echo "== git"; cat $S/git_receipts.tsv 2>/dev/null | cut -c1-120
echo "== dl4"; cat $S/dl4_receipts.tsv 2>/dev/null | cut -c1-120; ls $S | grep done
df -h $N | tail -1; du -sh $N/models/_k1x_incoming2 2>/dev/null
