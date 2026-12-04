# A10 (ПРИПАРКОВАНО, ждёт Создателя): повторный запуск full_enable (s3 веб-редизайн) на ИСПРАВЛЕННОМ редизайне web-live-redesign @7f4430b.
# Причина: в cards.js исправлен regex ECharts (/<\s*\w/ -> /<[a-zA-Z/!]/; не отвергает «<18», «x < y»). tip ветки теперь 7f4430b, а ворота s3 пинят 8ddea9c ("неутверждённый код не выкатываем") -> s3 в HOLD, пока Создатель не утвердит новый SHA. Diff: одна строка в src/cards.js.
# Предпосылки: установлен Playwright (A9), иначе s3 остаётся HOLD (смок без браузера запрещён). Смок теперь: 2 содержательных хода (карточки+диаграмма, фото) + проверка DOM .cb. Живой веб переключается ТОЛЬКО при PASS; авто-откат сохранён.
# Активация одной строкой:  git mv control/approved/A10_full_enable_rerun_redesign_7f4430b.cmd control/slot28.cmd && git commit -m "approve A10 (redesign 7f4430b)" && git push origin ops-activate
cd /workspace/nox || exit 0
mkdir -p state/full_enable control_reports logs
S=control_repo/deploy/nox_full_enable.sh
[ -f "$S" ] || { echo "HOLD: нет $S"; exit 0; }
RUN=state/full_enable/runner_$(date +%s).sh; cp -f "$S" "$RUN"
NOX_REDESIGN_SHA=7f4430b NOX_DEPLOY_DIR=/workspace/nox/control_repo/deploy nohup setsid bash "$RUN" >> logs/full_enable.log 2>&1 < /dev/null &
sleep 2; echo "full_enable запущен (фон, redesign=7f4430b). Отчёт: control_reports/full_enable.txt"
