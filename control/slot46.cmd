# slot46: БЕЗОПАСНАЯ КОНСОЛИДАЦИЯ — снятие одобренного списка резервных/дублирующих моделей (роль забирает старшая) + избыточный супер-контекст ctx-1m.
# deploy/nox_consolidate_remove.py: для КАЖДОЙ позиции резолвит путь из model_map.json/диска//dev/shm, проверяет что покрывающая СТАРШАЯ реально есть (веса или /health),
# строит манифест sha256 (state/consolidate_manifest.tsv), удаляет ТОЛЬКО по манифесту с повторной сверкой size+mtime+sha+не открыт, выгружает копии из /dev/shm (RAM),
# отключает роль в NOX_LOAD_SKIP (state/nox_compute.env + compute_policy.json), чтобы загрузчик не тянул заново. Аномалия (>60 ГБ или >2 CORE) -> стоп, 0 удалений.
# Тело :8104, активный каскад, старшие/основные роли, обучение, 311.7 ГБ нужного — НЕ трогаются. Покрывающей нет -> резерв остаётся (fallback). Отчёт: control_reports/consolidate.txt.
cd /workspace/nox || exit 0
mkdir -p control_reports state logs
C=control_repo/deploy/nox_consolidate_remove.py
[ -f "$C" ] || { echo "HOLD: нет $C (git pull ops-activate в control_repo)"; exit 0; }
python3 -m py_compile "$C" || { echo "HOLD: py_compile $C не прошёл"; exit 0; }
timeout 3000 python3 -I "$C" --apply > control_reports/consolidate.run.log 2>&1
tail -60 control_reports/consolidate.txt 2>/dev/null | cut -c1-260
