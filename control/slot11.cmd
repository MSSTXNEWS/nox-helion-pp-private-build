# slot11: NOX OVERNIGHT (rev1) — безопасная ночная цепочка S1 каскад -> S2 load_all_models -> S3 selfwork night -> S4 features P0 (staging). Фоном, flock+сентинелы, идемпотентно. Отчёт: control_reports/overnight.txt
cd /workspace/nox || exit 0
mkdir -p state/overnight/done control_reports logs
S=control_repo/deploy/night/nox_overnight.sh
[ -f "$S" ] || { echo "HOLD: нет $S"; exit 0; }
RUN=state/overnight/runner_$(date +%s).sh; cp -f "$S" "$RUN"    # копия: git reset поллера не меняет исполняемый файл на лету
nohup setsid bash "$RUN" >> logs/overnight.log 2>&1 < /dev/null &
sleep 2; echo "overnight запущен (фон). Отчёт: control_reports/overnight.txt, шаги: state/overnight/done/"; tail -3 control_reports/overnight.txt 2>/dev/null
