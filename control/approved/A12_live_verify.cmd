# A12 (ПРИПАРКОВАНО, безопасно): ТОЛЬКО ЧТЕНИЕ - снять с живого сервера факты для раздела C чек-листа (docs/NOX_REMAINING_CHECKLIST.md): мозг/роли, совет d2/d3 не null и >=2 семейств, зеркало достижимо, сколько моделей скачано и уровень целостности манифестов,
# бюджет RAM, флаги/VRAM, ветка веба и вердикт смока, диск/карантин. Строки "VERIFY PASS|FAIL|INFO|WARN ..." пишутся в control_reports/full_enable.txt (видны на /status.html). Ничего не перезапускает, не качает, не удаляет. Нагрузка: 6 пробных /chat (d2/d3).
# Активация одной строкой:  git mv control/approved/A12_live_verify.cmd control/slot30.cmd && git commit -m "approve A12" && git push origin ops-activate
cd /workspace/nox || exit 0
S=control_repo/deploy/night/nox_live_verify.sh
[ -f "$S" ] || { echo "HOLD: нет $S (git pull ops-activate)"; exit 0; }
RUN=state/verify_runner_$(date +%s).sh; mkdir -p state; cp -f "$S" "$RUN"
NOX_ROOT=/workspace/nox NOX_DEPLOY_DIR=/workspace/nox/control_repo/deploy nohup setsid bash "$RUN" >> logs/live_verify.log 2>&1 < /dev/null &
sleep 2; echo "live_verify запущен (фон, ~5-15 мин из-за пробы совета). Результат: tail -30 control_reports/full_enable.txt  (/status.html)"
