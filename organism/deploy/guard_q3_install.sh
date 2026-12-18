#!/bin/bash
# Ставит сервис nox_guard_q3 (Qwen3Guard-Gen-0.6B, CPU, 127.0.0.1:8121) как supervisor-программу. Использует `add` (НЕ `update`: update останавливает autostart=false роли).
# --rollback: удалить программу. Ничего чужого не трогает.
cd /workspace/nox 2>/dev/null || { echo no_root; exit 1; }
[ -e channel/STOP ] && { echo STOP; exit 0; }
SRC=$(dirname "$0")/nox_guard_q3.py
if [ "$1" = "--rollback" ]; then supervisorctl stop nox_guard_q3; F=$(grep -rl "program:nox_guard_q3" /etc/supervisor* /workspace/nox 2>/dev/null | head -1); [ -n "$F" ] && rm -f "$F" && supervisorctl reread && supervisorctl remove nox_guard_q3; echo rolled_back; exit 0; fi
ref=$(grep -rl "program:nox_svc_life" /etc/supervisor* /workspace/nox 2>/dev/null | grep -v '\.pre_' | head -1)
[ -z "$ref" ] && { echo NO_SUPERVISOR_CONF; exit 2; }
D=$(dirname "$ref"); echo conf_dir=$D
cp "$SRC" /workspace/nox/services/nox_guard_q3.py
cat > "$D/nox_guard_q3.conf" <<CONF
[program:nox_guard_q3]
command=/workspace/nox/venv_pkg/bin/python3 /workspace/nox/services/nox_guard_q3.py
directory=/workspace/nox
environment=CUDA_VISIBLE_DEVICES="",OMP_NUM_THREADS="2"
autostart=true
autorestart=true
startsecs=20
stdout_logfile=/workspace/nox/logs/nox_guard_q3.log
redirect_stderr=true
CONF
mkdir -p /workspace/nox/logs
supervisorctl reread | tail -2; supervisorctl add nox_guard_q3 | tail -2
for i in $(seq 1 30); do curl -s -m 2 http://127.0.0.1:8121/ >/dev/null && { echo guard_up_after_${i}x4s; exit 0; }; sleep 4; done
echo GUARD_NOT_UP; tail -5 /workspace/nox/logs/nox_guard_q3.log; exit 3
