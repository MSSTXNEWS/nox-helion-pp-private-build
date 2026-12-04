# slot181 ШАГ 0: полная остановка ПРИКЛАДНОГО NOX через supervisor. Сохраняем живыми: поллер/control, sshd, мост (scp-loop), supervisord, nox_lymph (нужна для Шага 1b).
# Ничего не удаляется, только supervisorctl stop. Обратимо: supervisorctl start (Шаг 4).
cd /workspace/nox || exit 0
mkdir -p control_reports
KEEP='control_poll|nox_control|poller|ssh|bridge|scp|rsync|supervisord|supervisor_|nox_lymph|cron'
echo "--- uid ---"; id
supervisorctl status > control_reports/stop_before.txt 2>&1
echo "до: RUNNING=$(grep -c RUNNING control_reports/stop_before.txt) всего=$(wc -l < control_reports/stop_before.txt)"
echo "--- ПРОПУСКАЮ (keep) ---"; awk '{print $1}' control_reports/stop_before.txt | grep -E "$KEEP" | cat
NAMES=$(awk '$2=="RUNNING"||$2=="STARTING"||$2=="BACKOFF"{print $1}' control_reports/stop_before.txt | grep -Ev "$KEEP")
echo "к остановке: $(echo $NAMES | wc -w)"
# watchdog/guard-ы останавливаем первыми, чтобы не поднимали обратно
WD=$(echo "$NAMES" | grep -E "guard|watch|manager|keeper|bringup|channels|megastart|selfwork|night")
REST=$(echo "$NAMES" | grep -Fvx -f <(echo "$WD") )
[ -n "$WD" ] && timeout 120 supervisorctl stop $WD 2>&1 | tail -n 30
[ -n "$REST" ] && timeout 600 supervisorctl stop $REST 2>&1 | tail -n 250
sleep 5
supervisorctl status > control_reports/stop_after.txt 2>&1
echo "--- после ---"; echo "RUNNING=$(grep -c RUNNING control_reports/stop_after.txt)"; grep RUNNING control_reports/stop_after.txt | cat
echo "--- вне supervisor: nox-процессы ---"; ps -eo user=,pid=,etime=,cmd= | grep -E "llama-server|llama-swap|vllm|uvicorn|razum|nox_" | grep -v grep | cut -c1-170 | head -40
echo "--- GPU/RAM ---"; nvidia-smi --query-gpu=memory.used,memory.total --format=csv 2>&1 | head -5
echo "--- поллер жив? ---"; ps -eo user=,pid=,cmd= | grep -E "control_poll" | grep -v grep | cut -c1-150
echo "STOP_DONE $(date -u +%FT%TZ)" | tee control_reports/stop_done.txt
