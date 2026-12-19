#!/bin/bash
N=/workspace/nox; [ -e $N/channel/STOP ] && { echo STOP; exit 0; }
python3 $N/state/lanes_repo/nox-control/k1ch/payload/k1s_247_patch.py || exit 1
supervisorctl restart nox_swarm_247 2>&1 | tail -2; sleep 30; supervisorctl status nox_swarm_247; tail -n 4 $N/logs/pods/nox_swarm_247.log | cut -c1-250
echo "== mm diag"; grep -i "model_manager" /var/log/supervisor/supervisord.log 2>/dev/null | tail -6 | cut -c1-200; ls /var/log/supervisor 2>/dev/null | head -3
grep -rIl "STOPPED\|supervisorctl stop" $N/ops/selfheal $N/ops/nox_manager -s 2>/dev/null | head -4; ls -la $N/state/selfheal.off $N/state/nox_model_manager.off 2>&1 | cut -c1-120
echo "== T5"; grep -rIl "T5" $N/state $N/brain $N/organs --include=*.json --include=*.md -s 2>/dev/null | grep -i "cal\|brier\|bench" | head -6
