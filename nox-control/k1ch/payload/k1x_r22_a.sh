#!/bin/bash
N=/workspace/nox
echo "## SUP"; supervisorctl status | awk '{print $1":"$2}' | tr '\n' ' '; echo
echo "## PORTS"; ss -ltnp 2>/dev/null | awk 'NR>1{split($4,a,":");p=a[length(a)];n=$6;gsub(/.*\("/,"",n);gsub(/".*/,"",n);print p"="n}' | sort -n | uniq | tr '\n' ' '; echo
echo "## SWAP8290"; curl -s -m5 http://127.0.0.1:8290/v1/models | python3 -c "import json,sys;print([m['id'] for m in json.load(sys.stdin)['data']])" 2>&1 | cut -c1-900
curl -s -m5 http://127.0.0.1:8290/running | head -c 500; echo
echo "## SWAP8200"; curl -s -m5 http://127.0.0.1:8200/v1/models | python3 -c "import json,sys;print([m['id'] for m in json.load(sys.stdin)['data']])" 2>&1 | cut -c1-900
curl -s -m5 http://127.0.0.1:8200/running | head -c 400; echo
echo "## RES"; df -h /workspace | tail -1; nvidia-smi --query-gpu=memory.used,memory.total,temperature.gpu,utilization.gpu --format=csv,noheader; free -g | sed -n 2p; uptime | sed 's/.*load/load/'
echo "## LOGS"; for l in swarm_100ch swarm_247 autopilot web_server; do f=$(ls -t /var/log/supervisor/nox_${l}*stderr*.log /var/log/supervisor/nox_${l}*.log 2>/dev/null | head -1); echo "-- $l $f"; [ -n "$f" ] && tail -n 6 $f | cut -c1-200; done
