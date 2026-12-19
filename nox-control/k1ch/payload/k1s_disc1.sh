#!/bin/bash
N=/workspace/nox; O=$N/state/audit_live; mkdir -p $O; F=$O/disc1.txt; : > $F
exec >$F 2>&1
echo "## swap/llama-swap"; supervisorctl status nox_llama_swap; grep -h "program:nox_llama_swap" -A3 /etc/supervisor/conf.d/*.conf | cut -c1-250
curl -s -m 5 http://127.0.0.1:8290/running | head -c 600; echo; curl -s -m 5 -o /dev/null -w "metrics:%{http_code}\n" http://127.0.0.1:8290/metrics
ls $N/swap; ls $N/logs/pods | grep -i swap; ls $N/agent/out | grep -i swap
echo "## governor"; find $N -maxdepth 4 -iname '*governor*' -not -path '*/venv*' -not -path '*lanes_repo*' 2>/dev/null | head; supervisorctl status nox_governor_live nox_unhold nox_swarm_100ch
echo "## OM"; grep -rIl "OM-0[0-9][0-9]\|OM_0[0-9][0-9]" $N/organs $N/ops $N/state/proposals -s 2>/dev/null | head -8; ls $N/organs
echo "## registry"; ls -la $N/state/task_admin | head; ls $N/deploy 2>&1 | head -5; ls -la $N/deploy/function_registry.json 2>&1
echo "## mcp"; ls $N/mcp_quarantine $N/state/mcp_quarantine 2>&1 | head -3
echo "## autopilot cfg"; python3 -c "
import json;d=json.load(open('$N/config/autopilot_gates.json'));print(list(d.keys()));print(d.get('purge_protected'),d.get('quarantine_hours'),d.get('limits'))" 2>&1 | cut -c1-900
grep -n "quarantine\|live_refs\|max_per_hour\|per_hour\|log_max\|STOP\|idempot" $N/ops/autopilot/nox_autopilot.py | head -30 | cut -c1-160
echo "## swarm"; ls $N/state/swarm | head -20; env | grep -i SWARM_SLOTS; grep -rn "SWARM_SLOTS" $N/organs $N/agent/nox_ops -s --include=*.py | head -4 | cut -c1-200
