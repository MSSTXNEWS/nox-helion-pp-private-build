#!/bin/bash
# Установить саморазумный менеджер NOX постоянной службой (24/7 внутри нокс)
R=/workspace/nox; D=$(cd "$(dirname "$0")" && pwd); OPS=$R/ops/nox_manager; mkdir -p "$OPS"
cp "$D"/dl_daemon.py "$D"/disk_registry.py "$D"/nox_manager_loop.py "$D"/model_map.json "$D"/stream_loader.sh "$OPS"/ 2>/dev/null
echo "модули менеджера установлены в $OPS"
# каталог конфигов supervisor (НЕ грепать весь /workspace/nox — там сотни ГБ моделей, зависнет)
CONF=$(dirname "$(grep -rl 'nox_llama_swap' /etc/supervisor* 2>/dev/null | grep -E '\.conf$' | head -1)")
[ -d "$CONF" ] || CONF=/etc/supervisor/conf.d
echo "supervisor conf.d: $CONF"
cat > "$CONF/nox_model_manager.conf" <<CFG
[program:nox_model_manager]
command=/bin/bash -lc 'while true; do $R/venv/bin/python $OPS/nox_manager_loop.py; sleep 600; done'
directory=$R
autostart=true
autorestart=true
stdout_logfile=$R/agent/out/nox_model_manager.log
stderr_logfile=$R/agent/out/nox_model_manager.err
CFG
cp "$D"/night_absorb.py "$OPS"/ 2>/dev/null
cat > "$CONF/nox_night_absorb.conf" <<CFG
[program:nox_night_absorb]
command=/bin/bash -lc 'while true; do H=$(date +%H%M); if [ "$H" -ge 0430 ] && [ "$H" -le 0445 ]; then $R/venv/bin/python $OPS/night_absorb.py; fi; sleep 600; done'
directory=$R
autostart=true
autorestart=true
stdout_logfile=$R/agent/out/nox_night_absorb.log
stderr_logfile=$R/agent/out/nox_night_absorb.err
CFG
cp "$D"/nox_control_poll.py "$OPS"/ 2>/dev/null
cat > "$CONF/nox_control_poll.conf" <<CFG
[program:nox_control_poll]
command=/bin/bash -lc 'while true; do $R/venv/bin/python $OPS/nox_control_poll.py; sleep 30; done'
directory=$R
autostart=true
autorestart=true
stdout_logfile=$R/agent/out/nox_control_poll.log
stderr_logfile=$R/agent/out/nox_control_poll.err
CFG
supervisorctl reread 2>&1 | tail -2; supervisorctl update 2>&1 | tail -3; supervisorctl start nox_model_manager 2>&1 | tail -1
echo "служба nox_model_manager: $(supervisorctl status nox_model_manager 2>/dev/null)"
