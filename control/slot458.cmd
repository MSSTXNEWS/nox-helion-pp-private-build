# slot458 P0: ЭКСПРЕСС-ПОДЪЁМ NOX (обратный шаг к slot181) + пруф. Обучение/деньги/ключи не трогаем. Отчёт: control_reports/express_up.txt
cd /workspace/nox || exit 0
T=control_repo/tools/nox_express_up.sh
[ -f "$T" ] || { echo "HOLD: нет $T (git pull control_repo)"; exit 0; }
bash -n "$T" || { echo "HOLD: синтаксис $T"; exit 0; }
if pgrep -f '[n]ox_express_up.sh' >/dev/null; then echo "уже идёт"; else : > control_reports/express_up.txt; nohup setsid bash "$T" >/dev/null 2>&1 < /dev/null & fi
for i in $(seq 1 78); do grep -q EXPRESS_DONE control_reports/express_up.txt 2>/dev/null && break; sleep 10; done
tail -n 70 control_reports/express_up.txt | cut -c1-260
