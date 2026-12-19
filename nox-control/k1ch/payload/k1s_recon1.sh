#!/bin/bash
# k1s recon1 (read-only): swarm / autopilot / model_manager
N=/workspace/nox; O=$N/state/k1s; mkdir -p $O
echo "== sup"; supervisorctl status 2>&1 | cut -c1-110 | head -60
echo "== swarm files"; ls -la $N/ops $N/ops/swarm* $N/organs/swarm 2>/dev/null | head -40
grep -rIl "swarm_100ch\|swarm_247\|ready_safe_batch" $N --include=*.py --include=*.conf --include=*.sh -s 2>/dev/null | grep -v "/venv\|site-packages\|lanes_repo\|k1integ_src" | head -20
echo "== conf"; ls /etc/supervisor/conf.d | grep -i "swarm\|auto\|model_man"
echo "== scaler"; head -c 800 $N/state/nox_subagents/scaler.status.json 2>&1
echo "== batch"; ls -la $N/state/proposals/contracts/ 2>&1 | head; wc -l $N/state/proposals/contracts/ready_safe_batch.jsonl 2>&1; tail -n 2 $N/state/proposals/contracts/ready_safe_batch.jsonl 2>&1 | cut -c1-400
echo "== ap"; ls -la $N/ops/autopilot $N/state/autopilot 2>&1 | head -20
