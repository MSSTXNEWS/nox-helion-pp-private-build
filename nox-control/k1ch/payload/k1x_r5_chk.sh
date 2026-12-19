#!/bin/bash
N=/workspace/nox
supervisorctl status nox_model_manager nox_proposal_promoter nox_selfheal nox_swarm_100ch nox_autopilot 2>&1 | awk '{print $1,$2,$3,$4}'
cat $N/state/k1x_dl/hf3_receipts.tsv 2>/dev/null | cut -c1-140; ls $N/state/k1x_dl | grep hf3_done
df -h $N | tail -1; uptime | sed 's/.*load/load/'; free -g | sed -n 2p
head -c 420 $N/state/omni/governor_live.json; echo
python3 $N/organs/swarm/ready_task_gen.py status 2>&1 | head -c 300
