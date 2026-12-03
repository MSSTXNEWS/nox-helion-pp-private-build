# slot1: ПОЛНЫЙ ЗАПУСК NOX (исполняется поллером автоматически). rev3
cd /workspace/nox || exit 0
echo "==== NOX FULL LAUNCH $(date -u +%FT%TZ) ===="
echo "-- старт всех служб (код NOX 24/7) --"
supervisorctl start all 2>&1 | tail -25
echo "-- bring-up: мозг/топология/ускорения/докачка/vacate --"
bash control_repo/deploy/nox_bringup.sh 2>&1 | tail -20
echo "-- служба студий :8791 --"
[ -f control_repo/deploy/studii/studii_bringup.sh ] && bash control_repo/deploy/studii/studii_bringup.sh 2>&1 | tail -6
echo "-- саморабота NOX (очередь канона на своих моделях) --"
supervisorctl start nox_selfwork 2>&1 | tail -2
venv/bin/python control_repo/deploy/razum/selfwork.py status 2>&1 | tail -4
echo "==== ИТОГ СТАТУС ===="
supervisorctl status 2>&1
echo "-- мозг :8790 --"; curl -s -m8 localhost:8790/health 2>&1 | head -c 500; echo
echo "-- студии :8791 --"; curl -s -m8 localhost:8791/health 2>&1 | head -c 500; echo
echo "-- каскад моделей --"; curl -s -m8 localhost:8200/v1/models | grep -o '"id"' | wc -l
df -h /workspace | tail -1
echo "-- раздача веба (ветка web-live) на :8080 --"
if [ ! -d webserve/.git ]; then git clone -q --depth 1 -b web-live https://github.com/MSSTXNEWS/nox-helion-pp-private-build webserve 2>&1 | tail -1; else git -C webserve fetch -q --depth 1 origin web-live 2>/dev/null && git -C webserve reset -q --hard origin/web-live 2>/dev/null; fi
pkill -f "http.server 8080" 2>/dev/null; sleep 1
( cd webserve && nohup python3 -m http.server 8080 --bind 0.0.0.0 > /workspace/nox/agent/out/webserve.log 2>&1 & )
echo "веб на :8080 (нужен проброс порта 8080 на Vast.ai)"
echo "==== NOX LAUNCH DONE ===="
