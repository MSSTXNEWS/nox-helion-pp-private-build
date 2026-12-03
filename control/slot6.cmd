# slot6: освобождение места + докачка апгрейдов (исполняется поллером). rev4
cd /workspace/nox || exit 0
echo "== vacate --apply (освободить место под апгрейды, с sha-манифестом) =="
venv/bin/python control_repo/deploy/studii/vacate.py --apply 2>&1 | tail -18
echo "== свободно после vacate =="; df -h /workspace | tail -1
echo "== старт докачки (нано первыми, 10 потоков) =="
cp control_repo/deploy/model_map.json state/model_map.json 2>/dev/null
pkill -f dl_daemon.py 2>/dev/null; sleep 1
nohup venv/bin/python control_repo/deploy/dl_daemon.py > agent/out/dl_daemon.log 2>&1 &
echo "ЗАГРУЗЧИК PID $!"
sleep 6; echo "== хвост лога докачки =="; tail -12 agent/out/dl_daemon.log
echo "== статус моделей =="; venv/bin/python control_repo/deploy/studii/models53.py status 2>&1 | head -6
df -h /workspace | tail -1
