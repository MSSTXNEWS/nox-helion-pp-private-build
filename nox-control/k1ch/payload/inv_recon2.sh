#!/bin/bash
cd /workspace/nox
echo "== selfheal.off"; ls -la state/selfheal.off; head -c 400 state/selfheal.off; echo; tail -5 state/selfheal/blockers.json | cut -c1-400; tail -3 logs/nox_selfheal.log | cut -c1-300
echo "== sv confs"; ls /etc/supervisor/conf.d 2>/dev/null | head -80 | tr '\n' ' '; echo
for n in swarm_247 swarm_100ch model_manager selfheal; do f=$(ls /etc/supervisor/conf.d/*$n* 2>/dev/null|head -1); echo "-- $f"; cat $f 2>/dev/null | cut -c1-250; done
echo "== swarm files"; ls -la swarm* ops/swarm* 2>/dev/null | head -30; find /workspace/nox -maxdepth 2 \( -name 'swarm_247*' -o -name 'swarm_100ch*' \) 2>/dev/null
echo "== proc"; ps -eo pid,ni,pcpu,pmem,etimes,args --sort=-pcpu | head -14 | cut -c1-200; uptime
echo "== patch"; ls -la features/*.patch features/patches 2>/dev/null; find /workspace/nox -maxdepth 4 -name '*glob_fix*' 2>/dev/null | head
echo "== pkg detail"; ls pkg/001_llama-swap pkg/004_instructor pkg/009_prometheus-client | head -20; ls pkg_installed 2>&1 | head; ls pkg/npm 2>&1|head -3
echo "== venv_pkg"; /workspace/nox/venv_pkg/bin/pip list 2>/dev/null | grep -iE 'instructor|outlines|json.repair|huey|tenacity|prometheus|psutil|pyzmq|msgspec|zstandard|uvloop|hypothesis|opentelemetry|nvidia-ml|apscheduler|litellm|nats|gepa' 
echo "== swap cfg"; ls /workspace/nox/ops/llama_swap* /workspace/nox/llama_swap* 2>/dev/null | head; ps -eo args | grep -m2 '[l]lama-swap' | cut -c1-250
echo "== chat sig"; ls -la state/chat_active* channel 2>&1 | head -12; ls state | head -100 | tr '\n' ' '
