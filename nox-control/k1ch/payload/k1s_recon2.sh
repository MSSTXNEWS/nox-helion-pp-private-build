#!/bin/bash
N=/workspace/nox
echo "== model_manager"; supervisorctl status nox_model_manager 2>&1; ls /etc/supervisor/conf.d | grep -i model; 
C=$(ls /etc/supervisor/conf.d/*model_manager* 2>/dev/null|head -1); [ -n "$C" ] && grep -v -i "token\|key\|secret" $C | head -20
echo "== logs"; for f in /var/log/supervisor/nox_model_manager*; do echo $f; tail -n 12 $f | cut -c1-300; done 2>/dev/null | head -50
echo "== locks"; find $N -maxdepth 4 -name '*model_manager*' -not -path '*/venv*' 2>/dev/null | head; find $N/state /run/nox -maxdepth 3 -name '*.lock' 2>/dev/null | head -20
ps -eo pid,etimes,args | grep -i "model_manager" | grep -v grep | cut -c1-200
echo "== swarm247"; ls $N/state | grep -i swarm; ls $N/state/swarm 2>/dev/null | head -30
echo "== t5"; find $N -maxdepth 4 \( -iname '*t5*calib*' -o -iname '*calibr*' \) -not -path '*/venv*' 2>/dev/null | head
echo "== plan"; ls $N/NOX_ПЛАН* $N/state/*PLAN* $N/state/*plan* 2>/dev/null | head
echo "== sys"; nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader; uptime; free -g | sed -n 2p; df -h /workspace | tail -1
