#!/bin/bash
# NOX: единый запуск ВСЕГО 24/7 — мозг + службы + каскад/модели + студии + саморабота + веб + вотчдог. Идемпотентно.
cd /workspace/nox 2>/dev/null || exit 1
PY=/workspace/nox/venv/bin/python; [ -x "$PY" ] || PY=$(command -v python3)
mkdir -p logs ops
# тело напрямую на :8104 (swap бывает отдаёт <8 моделей и не маршрутизирует тело) — работает всегда
export NOX_BODY_URL="${NOX_BODY_URL:-http://127.0.0.1:8104}"
echo "==== NOX LAUNCH ALL $(date -u +%FT%TZ) ===="
echo "NOX_BODY_URL=$NOX_BODY_URL"


echo "-- 1) МОЗГ (razum :8790; не под supervisor — поднимаем сами) --"
# живая папка мозга
RZDIR=/workspace/nox/razum; [ -f "$RZDIR/razum_service.py" ] || RZDIR=/workspace/nox/deploy/razum
# свежий common.py (думающие модели) в живую папку
[ -f control_repo/deploy/razum/common.py ] && cp -f control_repo/deploy/razum/common.py "$RZDIR/common.py" 2>/dev/null
fuser -k 8790/tcp 2>/dev/null; sleep 1
( cd "$RZDIR" && nohup "$PY" razum_service.py > /workspace/nox/logs/razum.log 2>&1 & )
echo "мозг запущен из $RZDIR"

echo "-- 2) ВСЕ службы supervisor (код NOX 24/7) --"
supervisorctl start all 2>&1 | tail -25

echo "-- 3a) bring-up: модели/топология/ускорения (ПЕРВЫМ, чтобы не откатил swap) --"
NOX_BRINGUP_SWAP=0 bash control_repo/deploy/nox_bringup.sh 2>&1 | tail -15
echo "-- 3b) каскад: советники в swap (ПОСЛЕДНИМ — консилиум остаётся) --"
bash control_repo/deploy/fix_cascade.sh 2>&1 | tail -18
echo "-- 3c) топология с консилиумом (мозг подхватит по mtime) --"
"$PY" control_repo/deploy/razum/brain_boot.py 2>&1 | tail -3
"$PY" -c "import json;t=json.load(open('state/nox_topology.json'));a=t.get('advisors') or {};print('советники UP:',[k for k,v in a.items() if v.get('status')=='up'])" 2>/dev/null

echo "-- 4) студии :8791 (в фоне с таймаутом, чтобы не вешать запуск) --"
[ -f control_repo/deploy/studii/studii_bringup.sh ] && timeout 90 bash control_repo/deploy/studii/studii_bringup.sh 2>&1 | tail -5
echo "(студии: если не успели за 90с — догрузятся сами, чат от них не зависит)"

echo "-- 5) саморабота NOX (очередь канона на своих моделях, стейджинг) --"
supervisorctl start nox_selfwork 2>/dev/null | tail -1

echo "-- 6) веб + адаптер протокола на 8080 (для SSH -L туннеля) --"
bash control_repo/deploy/serve_web_8080.sh 2>&1 | tail -10

echo "-- 7) ВОТЧДОГ мозга 24/7 (если упал — поднять) --"
cat > ops/razum_watchdog.sh <<'WD'
#!/bin/bash
cd /workspace/nox 2>/dev/null || exit 0
PY=/workspace/nox/venv/bin/python; [ -x "$PY" ] || PY=$(command -v python3)
export NOX_BODY_URL="${NOX_BODY_URL:-http://127.0.0.1:8104}"
RZDIR=/workspace/nox/razum; [ -f "$RZDIR/razum_service.py" ] || RZDIR=/workspace/nox/deploy/razum
while true; do
  curl -s -m5 localhost:8790/health 2>/dev/null | grep -q '"ok"' || { ( cd "$RZDIR" && nohup "$PY" razum_service.py > /workspace/nox/logs/razum.log 2>&1 & ); }
  # веб тоже держим
  curl -s -o /dev/null -m5 localhost:8080/ 2>/dev/null || bash /workspace/nox/control_repo/deploy/serve_web_8080.sh >/dev/null 2>&1
  sleep 25
done
WD
chmod +x ops/razum_watchdog.sh
# снять старый вотчдог по маркеру-файлу (без pkill по имени, чтобы не самоубиться)
[ -f ops/razum_watchdog.pid ] && kill "$(cat ops/razum_watchdog.pid)" 2>/dev/null
nohup bash ops/razum_watchdog.sh > logs/razum_watchdog.log 2>&1 &
echo $! > ops/razum_watchdog.pid
echo "вотчдог 24/7 запущен (pid $(cat ops/razum_watchdog.pid))"

echo "-- 7b) ПОЛЛЕР GitHub (в фоне, с таймаутом — чтобы не вешал запуск) --"
( timeout 60 bash control_repo/deploy/install_services.sh >/workspace/nox/logs/install_services.log 2>&1; supervisorctl start nox_control_poll >/dev/null 2>&1 ) &
echo "поллер ставится в фоне (лог logs/install_services.log)"

echo "-- 8) возобновляю докачку моделей в фоне --"
pkill -CONT -f dl_daemon.py 2>/dev/null
supervisorctl start nox_model_manager 2>/dev/null | tail -1

sleep 8
echo "==== ИТОГ СТАТУС ===="
supervisorctl status 2>&1 | tail -25
echo "-- мозг :8790 --"; curl -s -m10 localhost:8790/health; echo
echo "-- студии :8791 --"; curl -s -m8 localhost:8791/health | head -c 160; echo
echo "-- каскад моделей :8200 --"; curl -s -m10 localhost:8200/v1/models | grep -o '"id"' | wc -l
echo "-- веб :8080 --"; curl -s -o /dev/null -w "%{http_code}\n" -m6 localhost:8080/
echo "-- ТЕСТ ЧАТА (реальный вопрос) --"
curl -s -m120 -X POST localhost:8790/chat -H 'Content-Type: application/json' -d '{"q":"кратко: что такое сингулярность","source":"owner","depth":0}' | $PY -c "import sys,json;d=json.load(sys.stdin);print('ОТВЕТ:',(d.get('final') or '(пусто)')[:320]);print('path:',d.get('path'))" 2>/dev/null || echo "(чат сырой)"
df -h /workspace | tail -1
echo "==== LAUNCH ALL DONE ===="
