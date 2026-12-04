# [ревизия 04.12: пин обновлён 7f4430b -> round-3 6387bd7; tip другой = s3 HOLD. Активация - в строке ниже.]
# A10 (ПРИПАРКОВАНО, ждёт Создателя): повторный запуск full_enable (s3 веб-редизайн) на ИСПРАВЛЕННОМ редизайне web-live-redesign @6387bd7.
# Причина: в cards.js исправлен regex ECharts (/<\s*\w/ -> /<[a-zA-Z/!]/; не отвергает «<18», «x < y»). tip ветки теперь 6387bd7, а ворота s3 пинят 8ddea9c ("неутверждённый код не выкатываем") -> s3 в HOLD, пока Создатель не утвердит новый SHA. Diff: одна строка в src/cards.js.
# Предпосылки: установлен Playwright (A9), иначе s3 остаётся HOLD (смок без браузера запрещён). Смок теперь: 2 содержательных хода (карточки+диаграмма, фото) + проверка DOM .cb. Живой веб переключается ТОЛЬКО при PASS; авто-откат сохранён.
# Активация одной строкой:  git mv control/approved/A10_full_enable_rerun_redesign_round3.cmd control/slot28.cmd && git commit -m "approve A10 (redesign 6387bd7)" && git push origin ops-activate
cd /workspace/nox || exit 0
mkdir -p state/full_enable control_reports logs
S=control_repo/deploy/nox_full_enable.sh
[ -f "$S" ] || { echo "HOLD: нет $S"; exit 0; }
RUN=state/full_enable/runner_$(date +%s).sh; cp -f "$S" "$RUN"
NOX_ENABLE_STREAMING=1 NOX_PAR_ADV=1 NOX_ENABLE_REDESIGN=1 NOX_REDESIGN_SHA=6387bd7 NOX_DEPLOY_DIR=/workspace/nox/control_repo/deploy nohup setsid bash "$RUN" >> logs/full_enable.log 2>&1 < /dev/null &
sleep 2; echo "full_enable запущен (фон, redesign=6387bd7). Отчёт: control_reports/full_enable.txt"
