#!/bin/bash
# Установка studii на сервер: копия в /workspace/nox/studii (бэкап прежнего), проверка, статус моделей. Обучение НЕ включает.
set -e; R=/workspace/nox; S="$(cd "$(dirname "$0")" && pwd)"
[ -d $R/studii ] && cp -a $R/studii $R/studii.bak.$(date +%s)
mkdir -p $R/studii $R/state/legal_corpus/ru $R/state/legal_corpus/es $R/state/comfy_workflows
cp -a $S/*.py $S/*.sh $S/persona.json.example $R/studii/; cp -a $S/legal_corpus_seed $R/studii/; cp -a $S/comfy_workflows/photo.json $R/state/comfy_workflows/; mkdir -p $R/studii/tests; cp -a $S/tests/*.py $R/studii/tests/
cd $R/studii; PY=$R/venv/bin/python; [ -x $PY ] || PY=python3
$PY -m unittest discover -s tests 2>&1 | tail -4
$PY voice.py; $PY models53.py status | head -3; $PY train_infra.py report
# каскад: реестр tier'ов (disk/stream_ram/warm_gpu) и сбор трасс в корпус (обучение остаётся GATED без state/TRAIN_OK)
NOX_ROOT=$R $PY cascade.py registry; NOX_ROOT=$R $PY train_infra.py collect | tr -d '\n '; echo
# служба студий :8791 (supervisor/nohup) + регистрация + /health; обучение остаётся GATED
bash $R/studii/studii_bringup.sh || echo "studii_bringup: HOLD (см. $R/logs/studii.log)"
