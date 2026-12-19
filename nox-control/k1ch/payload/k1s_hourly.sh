#!/bin/bash
# почасовой отчёт состояния (read-only): supervisor, VRAM, load, свармы, автопилот
N=/workspace/nox; O=$N/state/k1s; mkdir -p $O
while true; do
  {
    echo "=== $(date -u +%FT%TZ) load: $(cut -d' ' -f1-3 /proc/loadavg)"
    nvidia-smi --query-gpu=memory.used,memory.total,temperature.gpu --format=csv,noheader 2>&1
    free -g | sed -n 2p; df -h /workspace | tail -1
    supervisorctl status 2>&1 | awk '{print $2}' | sort | uniq -c | tr '\n' ' '; echo
    supervisorctl status 2>&1 | grep -v RUNNING | cut -c1-90
    python3 - <<'P'
import json
for f in ("state/swarm/channels_100_status.json","state/swarm/swarm_247_status.json","state/autopilot/status.json"):
    try:
        d=json.load(open("/workspace/nox/"+f)); w=d.get("wave") or {}
        print(f.split("/")[-1], {k:d.get(k) for k in ("done_total","real_done_ok","legacy_stub_excluded","rate_tasks_per_min","state","cycle","consecutive_failures")}, w)
    except Exception as e: print(f, "ERR", e)
P
  } >> $O/hourly.log 2>&1
  tail -n 400 $O/hourly.log > $O/hourly.tmp && mv $O/hourly.tmp $O/hourly.log
  sleep 3600
done
