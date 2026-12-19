#!/bin/bash
N=/workspace/nox
echo "== state/swarm"; ls -la --time-style=+%d%H:%M $N/state/swarm | head -20
echo "== cpu_queue"; ls -la $N/state/cpu_queue | head; for d in $N/state/cpu_queue/*/; do echo "-- $d"; ls $d | head -5; done 2>/dev/null | head -30
echo "== 247 engine"; grep -n -E "queue|jsonl|def |environ|TASK|task_admin|inbox|glob" $N/organs/swarm/swarm_247_engine.py | head -60
echo "== 100ch fabric"; grep -n -E "queue|jsonl|def |environ|inbox|glob|status" $N/organs/swarm/swarm_100ch_fabric.py | head -40
echo "== proposals"; ls -la $N/state/proposals | head
