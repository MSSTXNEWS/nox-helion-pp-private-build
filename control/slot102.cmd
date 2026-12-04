# slot102: ОТВЕТНАЯ МАНЕРА NOX как у сильного ассистента (НАСТРОЙКА ПОВЕДЕНИЯ, не обучение весов; обучение OFF). deploy/nox_answer_style.py:
# манера+карточки (answer_style.json) · веб-поиск/новости -> источники -> каскад (web_research; нет бэкенда = честный HOLD) · удержание контекста (dialog_ctx + M0-M7 + KV-префикс) · презентации из контекста (deck_builder).
# staging -> py_compile -> unit -> дымовой тест на фейковом теле -> установка с бэкапом -> рестарт ТОЛЬКО razum -> проверка; сбой = откат. Тело :8104/каскад/веса не трогаются.
# Фон (nohup setsid), flock state/answer_style.lock. Итог: control_reports/answer_style.txt. Повторная проверка: python3 -I control_repo/deploy/nox_answer_style.py --verify ; откат: --rollback.
cd /workspace/nox || exit 0
mkdir -p control_reports state logs
S=control_repo/deploy/nox_answer_style.py
[ -f "$S" ] || { echo "HOLD: нет $S (git pull ops-activate в control_repo)"; exit 0; }
python3 -m py_compile "$S" || { echo "HOLD: py_compile не прошёл"; exit 0; }
nohup setsid python3 -I "$S" --apply > control_reports/answer_style.run.log 2>&1 < /dev/null &
for i in $(seq 1 30); do grep -q 'answer_style конец\|HOLD\|FAIL\|уже выполняется\|ИСКЛЮЧЕНИЕ' control_reports/answer_style.run.log 2>/dev/null && break; sleep 5; done
head -c 3500 control_reports/answer_style.txt 2>/dev/null || echo "answer_style.txt ещё собирается (фон)"
