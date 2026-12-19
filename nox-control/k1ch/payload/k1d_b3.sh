#!/bin/bash
# Пакет 3: read-only /v7/* (модуль + генерация патча подключения; НЕ применяет). Запуск:
# git -C /workspace/nox/state/lanes_repo fetch -q origin claude/k1-integration-code && git -C /workspace/nox/state/lanes_repo show FETCH_HEAD:nox-control/k1ch/payload/k1d_b3.sh > /tmp/k1d_b3.sh && timeout 120 bash /tmp/k1d_b3.sh
N=/workspace/nox; R=$N/state/lanes_repo; D=$N/state/k1integ_src; PY=$N/venv/bin/python; [ -x $PY ] || PY=python3
mkdir -p $D; git -C $R fetch -q origin claude/k1-integration-code && git -C $R archive FETCH_HEAD nox-control/k1integ nox-control/k1ch/payload/k1d_discover_api.sh | tar -x -C $D || { echo FETCH_FAIL; exit 1; }; S=$D/nox-control/k1integ
mkdir -p $N/ops/api $D/patches; cp $S/ops/api/nox_v7_readonly.py $S/ops/api/make_server_patch.py $N/ops/api/; sha256sum $N/ops/api/*.py | cut -c1-70
echo "== tests (все пакеты)"; (cd $S && for t in tests/test_batch1.py tests/test_batch2.py tests/test_batch3.py; do timeout 100 $PY -W ignore -I $t 2>&1 | tail -2 | tr '\n' ' '; echo; done)
echo "== discover"; bash $D/nox-control/k1ch/payload/k1d_discover_api.sh 2>&1 | head -c 3500
echo "== патчи (не применяются)"
for f in $(grep -h -A6 -E "^\[program:(nox_web_server|nox_api_bridge)\]" /etc/supervisor/conf.d/*.conf | grep -o -E "[A-Za-z0-9_./-]+\.py" | sort -u | head -4); do [ -e "$f" ] || f="$N/$f"; [ -f "$f" ] || continue
  o=$D/patches/v7_readonly_$(basename $f).patch; $PY $N/ops/api/make_server_patch.py "$f" --out $o; echo "rc=$? $f"; [ -s $o ] && { echo "-- $o sha256 $(sha256sum $o|cut -c1-16)"; head -c 1500 $o; }; done
echo "== read-only модуль живьём (без сервера)"; NOX_ROOT=$N $PY -c "
import sys; sys.path.insert(0,'$N/ops/api'); import nox_v7_readonly as V, json
for p in V.ROUTES: print(p, json.dumps(V.handle('GET',p)[1],ensure_ascii=False)[:300])"
