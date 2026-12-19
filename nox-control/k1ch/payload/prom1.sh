#!/bin/bash
cd /workspace/nox
echo "== cron"; cat /etc/cron.d/nox_seed_backup 2>&1 | head -2
echo "== promoter conf"; grep -l proposal_promoter /etc/supervisor/conf.d/*.conf; 
grep -n "CORE" organs/fabric/nox_247_watchdog.py | head -3 | cut -c1-400
sed -n '36,64p' organs/fabric/nox_247_watchdog.py | cut -c1-180
echo "== promoter stop flags"; grep -n -i -E "stop|disable|\.off|exists\(\)" organs/swarm/proposal_promoter.py | head -12 | cut -c1-170
