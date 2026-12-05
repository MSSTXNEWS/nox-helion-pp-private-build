# slot472: СЛУЖБА 24/7 nox_lymph_guard (supervisor) + on-demand обёртка llama-swap + проверка согласованности загрузчиков. Обучение/деньги/ключи не трогаем.
cd /workspace/nox || exit 0
R=/workspace/nox; T=$R/control_repo/tools; REP=control_reports/lymph_guard_install.txt; mkdir -p control_reports state
{
echo "=== LYMPH GUARD INSTALL $(date -u +%FT%TZ)"
for f in nox_lymph_guard.py nox_refetch.py nox_patch_swap_ondemand.py; do python3 -m py_compile $T/$f && echo "compile ok $f" || { echo "HOLD compile $f"; exit 0; }; done
bash -n $T/nox_ensure_wrapper.sh && chmod +x $T/nox_ensure_wrapper.sh && echo "wrapper ok"
[ -f state/lymph_guard.json ] || echo '{"enabled": true, "start_pct": 85, "target_pct": 75, "alarm_pct": 95, "interval_s": 45, "mirror_pc": false, "dry": false}' > state/lymph_guard.json
cat state/lymph_guard.json
PY=$(command -v python3)
cat > /etc/supervisor/conf.d/nox_lymph_guard.conf <<CONF
[program:nox_lymph_guard]
command=/bin/bash -lc 'cd $R && exec $PY -I control_repo/tools/nox_lymph_guard.py'
autostart=true
autorestart=true
startretries=999
startsecs=5
directory=$R
stdout_logfile=$R/agent/out/nox_lymph_guard.log
redirect_stderr=true
CONF
timeout 20 supervisorctl reread 2>&1 | tail -2; timeout 30 supervisorctl update nox_lymph_guard 2>&1 | tail -2
sleep 8; timeout 8 supervisorctl status nox_lymph_guard
echo "== on-demand обёртка llama-swap: ПЛАН"; python3 -I $T/nox_patch_swap_ondemand.py
echo "== on-demand: ПРИМЕНЕНИЕ"; python3 -I $T/nox_patch_swap_ondemand.py --apply
echo "== согласованность загрузчиков (vacated-маркер)"; grep -n 'vacated' control_repo/deploy/dl_daemon.py control_repo/deploy/download_all.py control_repo/deploy/load_all_models.py | cut -c1-120 | head -6
echo "== пульс/лог службы"; cat state/lymph_guard.hb 2>/dev/null; tail -n 6 control_reports/lymph_guard.txt 2>/dev/null | cut -c1-200
echo "ПК-туннель: $(curl -s -m 5 -o /dev/null -w '%{http_code}' http://127.0.0.1:18765/backups/) (200 = PCLINK_START.cmd жив)"
echo "DISK: $(df -BG /workspace | tail -1)"
} 2>&1 | tee $REP
echo "$(date -u +%FT%TZ) lymph_guard установлен: см. $REP" >> control_reports/express_up.txt
