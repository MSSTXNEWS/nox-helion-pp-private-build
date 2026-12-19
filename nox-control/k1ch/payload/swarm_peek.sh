#!/bin/bash
# read-only: формат очередей роя
N=/workspace/nox
echo "== swarm dirs"; ls -la $N/state 2>/dev/null | grep -i -E "swarm|queue|proposal|task_admin" | head -20
for d in $N/state/swarm_247 $N/state/swarm_100ch $N/organs/swarm; do echo "== $d"; ls -la --time-style=+%H:%M $d 2>/dev/null | head -25; done
echo "== supervisor swarm"; supervisorctl status 2>/dev/null | grep -i -E "swarm|promot|task|queue" 
echo "== conf swarm"; ls /etc/supervisor/conf.d 2>/dev/null | grep -i swarm; for f in /etc/supervisor/conf.d/*swarm*; do echo "-- $f"; grep -E "^(command|directory|environment)" "$f" | cut -c1-300; done
