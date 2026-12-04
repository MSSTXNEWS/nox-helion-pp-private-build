#!/bin/bash
# slot162 — NOX Лист 4: capability registry (019), Strata manifest (MODEL-003-V4-01), пакет задачи (015) — READ-ONLY/staging.
# Пакет импортируется в staging-хранилище state/selfwork/packets (НЕ в очередь queue.jsonl; applied=false). Скачивания нет (ждёт owner_consent.json).
cd /workspace/nox || exit 0
mkdir -p state/eval
V=control_repo/deploy/nox_v4
[ -f "$V/capability.py" ] || { echo "HOLD: нет $V (git pull ops-activate в control_repo)"; exit 0; }
echo "--- capability registry (каталог целиком, без live-health) ---"
python3 -I $V/capability.py
echo "--- Strata disk sets / профили ---"
python3 -I $V/strata_manifest.py
python3 -I - <<'PY'
import sys; sys.path.insert(0, "control_repo/deploy/nox_v4")
import strata_manifest as S, json
print(json.dumps(S.download_plan(dict(pack="ultra", ple="q8")), ensure_ascii=False))
PY
echo "--- task packet: SRV-SELFWORK-015-V4-01 из docs/NOX_EXEC_4 (staging store) ---"
BASE=$(git -C control_repo rev-parse HEAD 2>/dev/null)
python3 -I $V/taskpacket.py import control_repo/docs/NOX_EXEC_4_UNIFIED_OPTIMIZATION_v4.md SRV-SELFWORK-015-V4-01 1QbdCtVKt4nUSrV5H6UVlJ-ZCSTsKNgdZ MSSTXNEWS/nox-helion-pp-private-build "$BASE" state/selfwork
echo "applied=false; скачиваний/удалений/обучения нет"
