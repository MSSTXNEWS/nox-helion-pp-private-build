#!/bin/bash
# Диагностика родного стека советников (advisor_router / keyless_shim / advisors_svc),
# чтобы направить мозг в живой роутер вместо мёртвого llama-swap. Только чтение, ничего не убивает.
OUT=/workspace/nox/logs/advisors_diag.txt; exec >"$OUT" 2>&1
echo "=== ДИАГ СОВЕТНИКОВ $(date -u +%FT%TZ) ==="

echo "== слушающие порты (порт -> pid/процесс) =="
ss -lptnH 2>/dev/null | awk '{print $4, $6}' | sed -E 's/.*:([0-9]+) .*pid=([0-9]+).*/\1 pid=\2/' | sort -un | head -60

echo
echo "== probe /v1/models и /health по портам 8100-8320, 8790-8792 =="
for p in 8100 8101 8102 8103 8104 8190 8192 8200 8201 8202 8203 8204 8205 8210 8211 8290 8300 8301 8302 8310 8320 8790 8791 8792; do
  r=$(curl -s -m3 "http://127.0.0.1:$p/v1/models" 2>/dev/null | head -c 160)
  [ -n "$r" ] && echo "  :$p /v1/models -> $r"
  h=$(curl -s -m2 "http://127.0.0.1:$p/health" 2>/dev/null | head -c 60)
  [ -n "$h" ] && echo "  :$p /health -> $h"
done

echo
echo "== advisor_router.py: порт/маршруты/апстримы =="
R=/workspace/nox/router/advisors/advisor_router.py
grep -nE 'port|listen|run\(|uvicorn|@app|@router|def |ADVISOR|upstream|target|http://127|models\[|alias' "$R" 2>/dev/null | head -40

echo
echo "== keyless_shim.py: порт/апстрим =="
K=/workspace/nox/router/advisors/keyless_shim.py
grep -nE 'port|listen|run\(|uvicorn|upstream|target|http://127|:8[0-9]{3}|def ' "$K" 2>/dev/null | head -25

echo
echo "== advisors_svc.py: что поднимает =="
S=/workspace/nox/venv_living/* ; grep -rnE 'port|listen|llama-server|spawn|popen|http://127|:8[0-9]{3}' /workspace/nox/ops/advisors_svc.py 2>/dev/null | head -20
find /workspace/nox -maxdepth 3 -name advisors_svc.py 2>/dev/null | head

echo
echo "== как мозг сейчас резолвит советников (топология + env) =="
cat /workspace/nox/state/nox_topology.json 2>/dev/null | head -c 800; echo
env | grep -iE 'NOX_.*URL|NOX_PORT|SVOD|ADVISOR' | head -20

echo
echo "=== КОНЕЦ ДИАГ ==="
