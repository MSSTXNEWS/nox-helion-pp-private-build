#!/bin/bash
# BOOT-восстановление после перезагрузки сервера: пути + резервы + ре-гидратация
R=/workspace/nox; OPS=$R/ops/nox_manager; PY=$R/venv/bin/python; [ -x "$PY" ]||PY=python3
echo "=== NOX boot-recovery ==="
# 1 ops-менеджер на томе? если нет — подтянуть из GitHub (резерв кода)
if [ ! -f "$OPS/nox_manager_loop.py" ]; then
  echo "ops-менеджер утерян — тяну из GitHub"; cd /tmp && rm -rf noxops && git clone --depth 1 -b ops-activate https://github.com/MSSTXNEWS/nox-helion-pp-private-build noxops && bash /tmp/noxops/deploy/install_services.sh
fi
# 2 поднять supervisor + менеджер (на случай если не автостартанул)
supervisorctl reread >/dev/null 2>&1; supervisorctl update >/dev/null 2>&1
supervisorctl start nox_model_manager 2>/dev/null | tail -1
supervisorctl start nox_llama_swap 2>/dev/null | tail -1
# 3 ре-гидратация: докачать недостающее по карте (с резерв-зеркалом)
cp "$OPS/model_map.json" "$R/state/model_map.json" 2>/dev/null
pkill -f dl_daemon.py 2>/dev/null; sleep 1
HF_HUB_ENABLE_HF_TRANSFER=1 nohup $PY "$OPS/dl_daemon.py" > $R/agent/out/dl_daemon.log 2>&1 & echo "ре-гидратация в 10 потоков пошла"
# 4 каскад само-лечение
$PY "$OPS/nox_manager_loop.py" 2>/dev/null | tail -1
echo "boot-recovery завершён. Пути моделей: $R/models (том). Резерв источник: HF + hf-mirror.com. Код: GitHub ops-activate."
