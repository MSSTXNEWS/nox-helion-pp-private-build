#!/bin/bash
# slot161 — NOX Лист 4 / SRV-MODEL-005-V4-01: DRY-RUN контракта снятия моделей. ТОЛЬКО план и отчёт. ФИЗИЧЕСКОГО УДАЛЕНИЯ НЕТ:
#  - запуск БЕЗ --apply; даже --apply отказывает без state/owner_consent.json c plan_sha этого плана (гейт 3);
#  - пишет state/consolidate_plan.<sha>.json, state/consolidate_manifest.tsv, control_reports/consolidate.txt; модели/NOX_LOAD_SKIP не трогает.
# Ожидаемо: все позиции BLOCKED, пока нет state/successor_receipts.json (квитанции покрытия функции/языков/версии на реальных задачах).
cd /workspace/nox || exit 0
mkdir -p state control_reports
C=control_repo/deploy/nox_consolidate_remove.py
[ -f "$C" ] || { echo "HOLD: нет $C"; exit 0; }
python3 -m py_compile "$C" control_repo/deploy/nox_v4/removal_contract.py || { echo "HOLD: py_compile не прошёл"; exit 0; }
timeout 900 python3 -I "$C" > control_reports/consolidate.dry.log 2>&1
tail -40 control_reports/consolidate.txt 2>/dev/null | cut -c1-260
echo "--- dry-run: ничего не удалено; ждёт решения владельца ---"
