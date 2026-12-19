#!/bin/bash
# Запуск: git -C /workspace/nox/state/lanes_repo fetch origin claude/k1-integration-code; git -C /workspace/nox/state/lanes_repo show FETCH_HEAD:nox-control/k1ch/payload/k1d_b1.sh > /tmp/k1d_b1.sh; bash /tmp/k1d_b1.sh
# Пакет 1 (k1-integration-code): свод, health contract, диагностика selfheal/model_manager, патч REGISTRY. Только копирование новых файлов + read-only проверки. STOP/секреты/каналы не трогает.
N=/workspace/nox; R=$N/state/lanes_repo; D=$N/state/k1integ_src; mkdir -p $D; git -C $R fetch -q origin claude/k1-integration-code && git -C $R archive FETCH_HEAD nox-control/k1integ | tar -x -C $D || { echo FETCH_FAIL; exit 1; }; S=$D/nox-control/k1integ; PY=$N/venv/bin/python; [ -x $PY ] || PY=python3
[ -e /run/nox/STOP ] || [ -e $N/STOP ] || [ -e $N/channel/STOP ] && { echo STOP; exit 0; }
for f in organs/svod/svod_adapter.py ops/health/health_contract.py ops/health/diag_stopped.py ops/registry/build_registry_glob_fix.py; do
  mkdir -p $N/$(dirname $f); [ -e $N/$f ] && cp $N/$f $N/swap/conf_backup/$(basename $f).bak_$(date +%s); cp $S/$f $N/$f; sha256sum $N/$f; done
echo "== tests"; (cd $S && timeout 120 $PY -I tests/test_batch1.py 2>&1 | tail -4); echo "tests_rc=$?"
echo "== svod status"; timeout 60 $PY $N/organs/svod/svod_adapter.py status | head -c 2500
echo "== diag (read-only)"; timeout 90 $PY $N/ops/health/diag_stopped.py diag | head -c 5000
echo "== health probe (пишет state/health/*.json)"; timeout 90 $PY $N/ops/health/health_contract.py probe | head -c 2500
echo "== registry dry-run"; timeout 120 $PY $N/ops/registry/build_registry_glob_fix.py --out /tmp/REGISTRY.fixed.json | head -c 2500
