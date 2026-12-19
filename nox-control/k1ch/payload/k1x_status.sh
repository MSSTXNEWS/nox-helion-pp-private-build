#!/bin/bash
N=/workspace/nox; D=$N/state/k1x_dl; B=$N/state/k1x_build
echo "== build"; for f in $B/*.status $B/*.commit; do echo "$(basename $f): $(cat $f)"; done 2>/dev/null; tail -2 $B/llama.cpp.log | cut -c1-150
echo "== hf"; cat $D/hf_receipts.tsv 2>/dev/null | cut -c1-230; ls -la $N/models/_k1x_incoming 2>/dev/null | awk '{print $5,$9}'
echo "== pip_check"; head -8 $D/pip_check.txt | cut -c1-200
echo "== npm fails"; awk -F'\t' '$2=="" || $2 ~ /ERR|error/' $D/npm_receipts.tsv | cut -c1-150 | head; wc -l < $D/npm_receipts.tsv
echo "== load"; uptime; free -g|sed -n 2p; nvidia-smi --query-gpu=utilization.gpu,memory.used,temperature.gpu --format=csv,noheader; df -h $N|tail -1
cat $N/state/omni/governor_live.json 2>/dev/null | head -c 500
