#!/bin/bash
N=/workspace/nox; [ -e $N/channel/STOP ] && { echo STOP; exit 0; }
python3 $N/state/lanes_repo/nox-control/k1ch/payload/k1s_fabric_patch.py || exit 1
supervisorctl restart nox_swarm_100ch 2>&1 | tail -2; sleep 50; supervisorctl status nox_swarm_100ch
head -c 700 $N/state/swarm/channels_100_status.json; echo; tail -n 3 $N/state/swarm/swarm_100ch_ledger.jsonl | cut -c1-350; tail -n 5 $N/logs/pods/nox_swarm_100ch.log | cut -c1-250
echo "откат: cp <bak> swarm_100ch_fabric.py; supervisorctl restart nox_swarm_100ch"
