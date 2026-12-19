#!/bin/bash
N=/workspace/nox
df -h $N | tail -1
timeout 80 du -xsh $N/models/_k1x_incoming $N/build_k1x $N/pkg_web $N/venv_k1x_st $N/venv_k1x_garak $N/venv_pkg $N/state $N/logs $N/_to_delete_20261219 2>/dev/null
ls -la $N/models/_k1x_incoming | awk '{print $5,$9}'; cat $N/state/k1x_dl/hf_receipts.tsv 2>/dev/null | cut -c1-200
echo "== real handler check"; python3 - <<'PY'
import sys; sys.path.insert(0,'/workspace/nox')
from organs.swarm import safe_handlers as h
print(h.handle_code_check('organs/swarm/swarm_100ch_fabric.py'))
PY
grep -c . $N/state/swarm/swarm_100ch_ledger.jsonl; tail -2 $N/state/swarm/swarm_100ch_ledger.jsonl | cut -c1-250
