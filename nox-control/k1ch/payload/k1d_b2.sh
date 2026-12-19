#!/bin/bash
# Пакет 2: генератор ready-задач (+подача), лексикон/API, голос. Запуск:
# git -C /workspace/nox/state/lanes_repo fetch -q origin claude/k1-integration-code && git -C /workspace/nox/state/lanes_repo show FETCH_HEAD:nox-control/k1ch/payload/k1d_b2.sh > /tmp/k1d_b2.sh && timeout 170 bash /tmp/k1d_b2.sh
N=/workspace/nox; R=$N/state/lanes_repo; D=$N/state/k1integ_src; PY=$N/venv/bin/python; [ -x $PY ] || PY=python3
{ [ -e /run/nox/STOP ] || [ -e $N/STOP ] || [ -e $N/channel/STOP ]; } && { echo STOP; exit 0; }
mkdir -p $D; git -C $R fetch -q origin claude/k1-integration-code && git -C $R archive FETCH_HEAD nox-control/k1integ | tar -x -C $D || { echo FETCH_FAIL; exit 1; }; S=$D/nox-control/k1integ
for f in organs/swarm/ready_task_gen.py organs/lexicon/lexicon_core.py organs/lexicon/lexicon_api.py features/voice/voice.py; do
  mkdir -p $N/$(dirname $f); [ -e $N/$f ] && cp $N/$f $N/swap/conf_backup/$(basename $f).bak_$(date +%s); cp $S/$f $N/$f; sha256sum $N/$f | cut -c1-70; done
echo "== tests"; (cd $S && timeout 100 $PY -W ignore -I tests/test_batch2.py 2>&1 | tail -3)
echo "== handler check на 3 реальных carrier"; (cd $N && timeout 30 $PY - <<'PY'
import sys; sys.path.insert(0,'/workspace/nox')
from organs.swarm import safe_handlers as h
for c in ("organs/swarm/swarm_100ch_fabric.py","ops/nox_manager/nox_manager_loop.py","config/llama-swap-canon-v6.yaml"): print(h.handle_code_check(c))
PY
)
echo "== gen status/dry"; $PY $N/organs/swarm/ready_task_gen.py status; timeout 60 $PY $N/organs/swarm/ready_task_gen.py once --dry --n 500
echo "== gen REAL feed (n=500, подаёт только если ready_work<50)"; timeout 60 $PY $N/organs/swarm/ready_task_gen.py once --n 500
sleep 45; tail -c 400 $N/state/swarm/channels_100_status.json; echo; python3 -c "import json;d=json.load(open('$N/state/nox_subagents/scaler.status.json'));print({k:d.get(k) for k in('desired','why','live')},d.get('utilization_control',{}).get('ready_work'))"
