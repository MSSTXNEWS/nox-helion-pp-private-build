#!/bin/bash
# Ставит nox_lane_runner как supervisor-программу (add, не update). --rollback удаляет. Основной канал не затрагивается.
cd /workspace/nox 2>/dev/null || { echo no_root; exit 1; }
[ -e channel/STOP ] && { echo STOP; exit 0; }
if [ "$1" = "--rollback" ]; then supervisorctl stop nox_lane_runner; F=$(grep -rl "program:nox_lane_runner" /etc/supervisor* 2>/dev/null | head -1); [ -n "$F" ] && rm -f "$F" && supervisorctl reread && supervisorctl remove nox_lane_runner; echo rolled_back; exit 0; fi
SRC=$(dirname "$0")/nox_lane_runner.py; python3 -m py_compile $SRC || exit 2
ref=$(grep -rl "program:nox_guard_q3" /etc/supervisor* /workspace/nox 2>/dev/null | grep -v '\.pre_' | head -1); [ -z "$ref" ] && { echo NO_CONF; exit 2; }
cp $SRC /workspace/nox/services/nox_lane_runner.py; mkdir -p /workspace/nox/logs
cat > "$(dirname $ref)/nox_lane_runner.conf" <<CONF
[program:nox_lane_runner]
command=/workspace/nox/venv/bin/python /workspace/nox/services/nox_lane_runner.py
directory=/workspace/nox
autostart=true
autorestart=true
startsecs=10
stdout_logfile=/workspace/nox/logs/nox_lane_runner.log
redirect_stderr=true
CONF
supervisorctl reread | tail -2; supervisorctl add nox_lane_runner | tail -2; sleep 15; supervisorctl status nox_lane_runner; cat channel/lane_hb.json 2>&1; tail -3 logs/nox_lane_runner.log
