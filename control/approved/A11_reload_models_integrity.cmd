# A11 (ПРИПАРКОВАНО, ждёт Создателя): перезапуск загрузчика моделей на версии с НЕЗАВИСИМОЙ сверкой sha (ревизия 04.12): метаданные LFS-sha сверяются с huggingface.co (если достижим) и с deploy/model_pins.json;
# манифест state/model_shas/<имя>.json теперь ВСЕГДА пишется и несёт поле integrity (PINNED / CROSS-CHECKED / MIRROR-ONLY / NO-REFERENCE); карантин битого — внутри tmpfs (не пишет на диск /workspace).
# Зачем отдельно от slot27: код загрузчика изменился после его запуска, поллер не перезапускает неизменный слот. Останавливает ТОЛЬКО процессы загрузчика; тело/llama/swap не трогаются; веса в /dev/shm не удаляются.
# Активация одной строкой:  git mv control/approved/A11_reload_models_integrity.cmd control/slot29.cmd && git commit -m "approve A11" && git push origin ops-activate
cd /workspace/nox || exit 0
mkdir -p state/load_models logs
S=control_repo/deploy/load_all_models.sh
[ -f "$S" ] && [ -f control_repo/deploy/ram_budget.py ] && grep -q 'integrity' control_repo/deploy/load_all_models.py || { echo "HOLD: нет версии загрузчика с integrity (git pull ops-activate)"; exit 0; }
pkill -f 'state/load_models/runner_' 2>/dev/null; pkill -f 'deploy/load_all_models\.py' 2>/dev/null; sleep 3
PY=/workspace/nox/venv/bin/python; [ -x "$PY" ] || PY=python3
echo "--- бюджет RAM (cgroup) перед стартом:"; "$PY" -I control_repo/deploy/ram_budget.py --json
RUN=state/load_models/runner_$(date +%s).sh; cp -f "$S" "$RUN"
NOX_ROOT=/workspace/nox NOX_DEPLOY_DIR=/workspace/nox/control_repo/deploy NOX_LOAD_HEAVY=0 NOX_LOAD_GPU_TIER=0 nohup setsid bash "$RUN" >> logs/load_all_models.run.log 2>&1 < /dev/null &
sleep 3; echo "load_all_models (integrity v3) запущен. Смотреть: grep -E 'PROBE|RAM budget|целостность|SHA-MISMATCH|СТОРОЖ' logs/load_all_models.txt"
