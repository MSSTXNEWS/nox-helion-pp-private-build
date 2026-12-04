#!/bin/bash
# disk_cleanup.sh: канон-безопасная чистка /workspace. БЕЗ флагов = --plan (dry-run, ничего не меняет). Реальный запуск: --apply [--include-unmapped].
# Tier A удаляется (кэши/недокачки/мусор); Tier B (веса вне hot-набора) -> sha+манифест state/disk_cleanup_manifest.tsv -> _to_delete/ (обратимо); процессы не трогаются.
R="${NOX_ROOT:-/workspace/nox}"; export NOX_ROOT="$R"; D="${NOX_DEPLOY_DIR:-$(cd "$(dirname "$0")" && pwd)}"; mkdir -p "$R/logs" "$R/state"
exec 8>"$R/state/disk_cleanup.lock"; flock -n 8 || { echo "уже выполняется"; exit 0; }
PY="$R/venv/bin/python"; [ -x "$PY" ] || PY=python3
[ $# -eq 0 ] && set -- --plan
"$PY" -I "$D/disk_cleanup.py" "$@"; df -h "$R" | tail -1 | tee -a "$R/logs/disk_cleanup.txt"; exit 0
