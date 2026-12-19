#!/bin/bash
cd /workspace/nox
echo "### flint"; cat logs/inv_flint_smoke.log | cut -c1-600; curl -s -m 4 localhost:8290/running | head -c 300; echo
echo "### governor"; python3 -c "
import json;d=json.load(open('state/omni/governor_live.json'))
print({k:d[k] for k in ['samples','avg_cpu_pct','avg_ram_used_pct','avg_gpu_util_pct','avg_load1','cpu_pct','reserves_ok']})"
supervisorctl status nox_governor_live nox_llama_swap nox_swarm_247 nox_swarm_100ch nox_guard_q3 | cut -c1-90
ls channel/STOP 2>&1 | head -1
