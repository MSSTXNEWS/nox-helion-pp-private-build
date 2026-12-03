#!/bin/bash
# NOX MODEL MANAGER: мусор вон -> реестр -> докачка нужного в 10 потоков
cd /workspace/nox; PY=venv/bin/python; [ -x "$PY" ]||PY=python3; mkdir -p state agent/out
D=$(dirname "$0")
echo "### ЧИСТКА ЛИШНЕГО + РЕЕСТР ###"; $PY "$D/disk_registry.py"
echo; echo "### ДОКАЧКА НУЖНОГО (10 потоков, в фоне) ###"
cp "$D/model_map.json" state/model_map.json 2>/dev/null
pkill -f dl_daemon.py 2>/dev/null; sleep 1
nohup $PY "$D/dl_daemon.py" > agent/out/dl_daemon.log 2>&1 & echo "ЗАГРУЗЧИК PID $! (хвост: tail -f agent/out/dl_daemon.log)"
sleep 4; echo "--- старт лога ---"; tail -8 agent/out/dl_daemon.log
echo; df -h /workspace|tail -1
