#!/bin/bash
N=/workspace/nox; C=/etc/supervisor/conf.d/nox_swarm_100ch.conf
python3 $N/state/lanes_repo/nox-control/k1ch/payload/k1x_feed.py 300
if ! grep -q NOX_SWARM_100CH_WORKERS $C; then
  cp $C $N/swap/conf_backup/nox_swarm_100ch.conf.bak_k1x_$(date +%s)
  grep -q "^environment=" $C && sed -i 's/^environment=/environment=NOX_SWARM_100CH_WORKERS="12",/' $C || echo 'environment=NOX_SWARM_100CH_WORKERS="12"' >> $C
  supervisorctl reread 2>&1 | tail -2; supervisorctl update nox_swarm_100ch 2>&1 | tail -2
fi
grep -n environment $C; sleep 40; supervisorctl status nox_swarm_100ch; tail -c 600 $N/state/swarm/channels_100_status.json
