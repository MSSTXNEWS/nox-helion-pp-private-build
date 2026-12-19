#!/bin/bash
N=/workspace/nox; B=$N/state/proposals/contracts
ls -la --time-style=+%d%H:%M $B | head; wc -l $B/ready_safe_batch.jsonl
head -c 1500 $B/ready_safe_batch.jsonl; echo
echo "== scaler ready_work"; grep -n -i -E "ready_work|NO_READY|queue|jsonl|glob|def " $N/subagents/scaler.py | head -40
echo "== scaler status"; cat $N/state/*/scaler.status.json 2>/dev/null | head -c 800; ls $N/state | grep -i scal
