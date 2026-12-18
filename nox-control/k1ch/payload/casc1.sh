#!/bin/bash
echo "== gpu"; nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total --format=csv,noheader
nvidia-smi --query-compute-apps=pid,used_memory --format=csv,noheader
echo "== llama"; for p in $(pgrep -f llama-server); do echo "$p $(tr '\0' ' ' </proc/$p/cmdline | cut -c1-330)"; done
echo "== load"; uptime; free -g | sed -n 2p; nproc
echo "== top cpu"; ps -eo pid,pcpu,rss,comm,args --sort=-pcpu | head -9 | cut -c1-150
echo "== ports"; for pt in 8104 8110 8111 8112 8115 8120 8121 8200; do printf "$pt "; curl -s -m 2 -o /dev/null -w "%{http_code}\n" http://127.0.0.1:$pt/health || echo -; done
