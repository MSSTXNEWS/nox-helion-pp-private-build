#!/bin/bash
cd /workspace/nox
echo "== organs with self/write/plan in name"; ls organs/*/ 2>/dev/null | grep -i -E "self|write|plan|evolve|improv" | head -20
echo "== supervisor swarm/self"; supervisorctl status 2>/dev/null | grep -i -E "swarm|self|sleep|evol|plan|pod_" | head -20
echo "== proposals"; ls state/proposals | head; for d in state/proposals/*/; do echo "$d $(ls $d 2>/dev/null|wc -l)"; done | head -8
echo "== swarm status"; cut -c1-300 state/swarm/swarm_247_status.json; echo; cut -c1-250 state/swarm/channels_100_status.json
echo "== self plan files"; ls -la state/mind | grep -i -E "plan|self|goal" | head; cut -c1-300 state/goals.json
echo "== env gates"; grep -n -i -E "EXEC|APPLY|AUTO" organs/swarm/swarm_247.py 2>/dev/null | head -8 | cut -c1-160
