# A7b (ПРИПАРКОВАНО, ждёт Создателя): перезапуск загрузчика моделей на ИСПРАВЛЕННОЙ версии (бюджет RAM по cgroup контейнера + сторож тела :8104).
# Зачем: старый runner (slot14/A7) считал бюджет по хосту (MemAvailable-40ГБ) -> риск OOM тела. Новая версия: budget=min(tmpfs free, cgroup_limit-usage-max(40ГБ,25% лимита)); NOX_RAM_BUDGET_GB = жёсткий верх; нет cgroup -> потолок 32ГБ + WARNING.
# Останавливает ТОЛЬКО процессы загрузчика (runner_*.sh из state/load_models и load_all_models.py); тело/llama/swap не трогаются; веса в /dev/shm не удаляются.
# Активация одной строкой:  git mv control/approved/A7b_reload_models_cgroup_safe.cmd control/slot27.cmd && git commit -m "approve A7b" && git push origin ops-activate
cd /workspace/nox || exit 0
mkdir -p state/load_models logs
S=control_repo/deploy/load_all_models.sh
[ -f "$S" ] && [ -f control_repo/deploy/ram_budget.py ] || { echo "HOLD: нет исправленного загрузчика (git pull ops-activate)"; exit 0; }
pkill -f 'state/load_models/runner_' 2>/dev/null; pkill -f 'deploy/load_all_models\.py' 2>/dev/null; sleep 3
PY=/workspace/nox/venv/bin/python; [ -x "$PY" ] || PY=python3
echo "--- бюджет RAM (cgroup) перед стартом:"; "$PY" -I control_repo/deploy/ram_budget.py --json
df -h /dev/shm | tail -1
RUN=state/load_models/runner_$(date +%s).sh; cp -f "$S" "$RUN"
NOX_ROOT=/workspace/nox NOX_DEPLOY_DIR=/workspace/nox/control_repo/deploy NOX_LOAD_HEAVY=0 NOX_LOAD_GPU_TIER=0 nohup setsid bash "$RUN" >> logs/load_all_models.run.log 2>&1 < /dev/null &
sleep 3; echo "load_all_models (cgroup-safe) запущен. Смотреть: grep -E 'RAM budget|PROBE|СТОРОЖ' logs/load_all_models.txt"
