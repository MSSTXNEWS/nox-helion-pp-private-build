#!/bin/bash
echo "df: $(df -h /workspace | tail -1)"; nvidia-smi --query-gpu=memory.used,memory.total,temperature.gpu,utilization.gpu --format=csv,noheader; free -g | sed -n 2p; uptime | sed 's/.*load/load/'
supervisorctl status | awk '{print $1,$2}' | grep -i -E 'stt|autopilot|promoter|model_manager|web_server|swarm|comfy' | head -12
curl -s -m6 http://127.0.0.1:8091/v7/health/routes | python3 -c "
import json,sys,collections
d=json.load(sys.stdin);r=d['routes'];print(collections.Counter(v['state'] for v in r.values()))
for k,v in r.items():
    if v['state']!='no-data' or k.startswith('up:'): print(k,v['state'],v['reason'][:60])
print('events',d['events'])"
ss -ltn | awk 'NR>1{print $4}' | sed 's/.*://' | sort -n | uniq | tr '\n' ' '; echo
echo "stt8093=$(curl -s -m3 -o /dev/null -w '%{http_code}' http://127.0.0.1:8093/health)"
