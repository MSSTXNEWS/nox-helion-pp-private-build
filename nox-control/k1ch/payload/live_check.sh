#!/bin/bash
cd /workspace/nox
echo "== services"; supervisorctl status 2>/dev/null | awk '{print $1":"$2}' | tr '\n' ' '; echo
echo "== cron"; ls /etc/cron.d | grep -i nox | tr '\n' ' '; echo
echo "== v7"; for r in v126/status v126/registry v126/selfheal v125/master v125/heal v124/selfwrite v123/status v122/status v121/status v120/status v119/live_selfwrite v118/vital swarm/refill soul/status health/routes; do echo "$r $(curl -s -m 8 -o /tmp/r.txt -w '%{http_code}' http://127.0.0.1:18221/v7/$r) $(head -c 150 /tmp/r.txt | tr '\n' ' ')"; done
echo "== ports"; for p in 8091 8104 8110 8111 8112 8200 8290 18220 18221 8093 8095; do echo -n "$p=$(curl -s -m 5 -o /dev/null -w '%{http_code}' http://127.0.0.1:$p/health) "; done; echo
echo "== chat"; curl -s -m 60 -H 'Content-Type: application/json' -d '{"message":"Кратко: сколько будет 17*23 и кто ты?"}' http://127.0.0.1:8091/api/turn | head -c 1800; echo
echo "== gpu"; nvidia-smi --query-gpu=utilization.gpu,memory.used,temperature.gpu --format=csv,noheader
echo "== called generated?"; grep -rlE "organs[./]generated|live_registry|dispatch_master" services organs/swarm agent ops web/pkg --include=*.py 2>/dev/null | head -15
