#!/bin/bash
N=/workspace/nox
echo "== swarm conf"; grep -v -i "token\|key\|secret" /etc/supervisor/conf.d/nox_swarm_100ch.conf | cut -c1-250; grep -v -i "token\|key\|secret" /etc/supervisor/conf.d/nox_swarm_247.conf | cut -c1-250
echo "== ap"; ls -la $N/ops/autopilot $N/state/autopilot 2>&1 | head -20; head -c 600 $N/state/autopilot/status.json
echo "== scaler"; head -c 1000 $N/state/nox_subagents/scaler.status.json
echo "== batch"; B=$N/state/proposals/contracts/ready_safe_batch.jsonl; wc -l $B; tail -n 1 $B | cut -c1-300
echo "== 100ch"; head -c 500 $N/state/swarm/channels_100_status.json 2>/dev/null; head -c 500 $N/state/channels_100_status.json 2>/dev/null
echo "== 247"; head -c 800 $N/state/swarm_247_status.json; tail -n 3 $N/state/swarm_247_ledger.jsonl | cut -c1-400
