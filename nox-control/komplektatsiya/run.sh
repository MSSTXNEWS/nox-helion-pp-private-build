#!/bin/bash
# curl -fsSL <raw>/run.sh | bash -s plan   (или: resolve | stop | purge | download | link | start | optimize | all)
set -e
B="https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/claude/k1-status-20261217/nox-control/komplektatsiya"
D=/workspace/nox/channel/recomplect; mkdir -p $D; cd $D
curl -fsSL "$B/nox_recomplect.py?t=$(date +%s)" -o nox_recomplect.py
curl -fsSL "$B/komplektatsiya.manifest.json?t=$(date +%s)" -o komplektatsiya.manifest.json
python3 -m py_compile nox_recomplect.py
python3 nox_recomplect.py "${1:-plan}" --manifest $D/komplektatsiya.manifest.json "${@:2}" 2>&1 | tee -a $D/run_$(date +%s).log
