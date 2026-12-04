# A7 (ПРИПАРКОВАНО, ждёт Создателя): перезагрузка моделей В RAM (tmpfs /dev/shm/nox) с hf-mirror.com (основной) -> huggingface.co (запасной); ModelScope выключен (DNS-блок).
# Первой строкой лога — проба достижимости хостов. Веса на /workspace НЕ пишутся; не влезло в RAM-бюджет -> SKIP "too big for RAM budget". Фоном, возврат за секунды (лимит поллера 900с).
# Лог: logs/load_all_models.txt | живая карта: state/NOX_DOWNLOAD_MAP.live.md | отчёт: state/load_all_models_report.json
# Одобрить = одна строка:  git mv control/approved/A7_reload_models_ram.cmd control/slot14.cmd && git commit -m "approve A7" && git push origin ops-activate
cd /workspace/nox || exit 0
mkdir -p state/load_models logs
S=control_repo/deploy/load_all_models.sh
[ -f "$S" ] || { echo "HOLD: нет $S"; exit 0; }
RUN=state/load_models/runner_$(date +%s).sh; cp -f "$S" "$RUN"
NOX_ROOT=/workspace/nox NOX_DEPLOY_DIR=/workspace/nox/control_repo/deploy NOX_LOAD_HEAVY=0 NOX_LOAD_GPU_TIER=0 nohup setsid bash "$RUN" >> logs/load_all_models.run.log 2>&1 < /dev/null &
sleep 3; echo "load_all_models запущен (фон, RAM-only). Смотреть: tail -f logs/load_all_models.txt"; grep -E "PROBE|RAM:" logs/load_all_models.txt 2>/dev/null | tail -6
