# A6 (ЖДЁТ СОЗДАТЕЛЯ): NOX FULL ENABLE — «вау чат + вау веб»: флаги ускорений ВКЛ (стрим, параллельные советники, KV-кэш), перезапуск каскада и веб-адаптера,
# редизайн веба (web-live-redesign @8ddea9c) через staging-порт + смок-тест настоящим ходом: живой веб переключается ТОЛЬКО при PASS, иначе без изменений/откат.
# Затем load_all_models (фон, CPU/RAM), selfwork, features P0 (staging). Идемпотентно, фоном (поллер не блокируется). Отчёт: control_reports/full_enable.txt
# Одобрить = одна строка:  git mv control/approved/A6_full_enable.cmd control/slot13.cmd && git commit -m "approve A6" && git push origin ops-activate
# Выключатели до запуска: NOX_ENABLE_STREAMING=0 NOX_PAR_ADV=0 NOX_ENABLE_REDESIGN=0 (env в строке запуска ниже).
cd /workspace/nox || exit 0
mkdir -p state/full_enable control_reports logs
S=control_repo/deploy/nox_full_enable.sh
[ -f "$S" ] || { echo "HOLD: нет $S"; exit 0; }
RUN=state/full_enable/runner_$(date +%s).sh; cp -f "$S" "$RUN"      # копия: git reset поллера не меняет исполняемый файл на лету
NOX_DEPLOY_DIR=/workspace/nox/control_repo/deploy nohup setsid bash "$RUN" >> logs/full_enable.log 2>&1 < /dev/null &
sleep 2; echo "full_enable запущен (фон). Отчёт: control_reports/full_enable.txt; сентинелы: state/full_enable/latest -> run_*/done/"; tail -3 control_reports/full_enable.txt 2>/dev/null
