#!/bin/bash
cd /workspace/nox
echo "== time $(date -u +%T) uptime/load: $(cut -d' ' -f1-3 /proc/loadavg)"
echo "== STOP: $([ -e channel/STOP ] && echo ACTIVE || echo no)"
echo "== gpu"; nvidia-smi --query-gpu=memory.used,memory.free,utilization.gpu,temperature.gpu --format=csv,noheader
echo "== ram/disk"; free -g | sed -n 2p; df -h /workspace | tail -1
echo "== supervisor"; supervisorctl status 2>&1 | awk '{c[$2]++} END{for(k in c)print k,c[k]}'; supervisorctl status 2>&1 | grep -v RUNNING | cut -c1-90
echo "== ports"; for p in 8104 8110 8111 8112 8115 8120 8121 8200 8290 8091 18091 8500; do (timeout 1 bash -c "echo >/dev/tcp/127.0.0.1/$p" 2>/dev/null && echo -n "$p:up ") || echo -n "$p:down "; done; echo
echo "== heartbeats age(s)"; for f in channel/hb.json channel/lane_hb.json state/swarm/swarm_247_status.json state/swarm/channels_100_status.json; do echo "$f $(( $(date +%s) - $(stat -c %Y $f 2>/dev/null || echo 0) ))"; done
echo "== chat via proxy"; S=$(date +%s.%N); curl -s -m 60 http://127.0.0.1:8200/v1/chat/completions -H 'Authorization: Bearer none' -H 'Content-Type: application/json' -d '{"model":"reflex","messages":[{"role":"user","content":"Ответь одним словом: ОК"}],"max_tokens":8}' | cut -c1-200; echo; echo "t=$(echo "$(date +%s.%N) - $S" | bc)s"
echo "== top cpu"; ps -eo pcpu,pmem,args --sort=-pcpu | head -6 | cut -c1-110
