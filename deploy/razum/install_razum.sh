#!/usr/bin/env bash
# Ставит службу nox_razum (:8790) через nohup (без systemd-допущений). Идемпотентно. Бэкап не нужен — новые файлы.
set -u
R=/workspace/nox; S=$R/razum; mkdir -p $S $R/logs
cp -f "$(dirname "$0")"/*.py "$(dirname "$0")/micro_models.json" "$(dirname "$0")/MICRO_ASSETS_NOTICE.md" "$S/" || exit 1
pkill -f "razum/razum_service.py" 2>/dev/null; sleep 1
cd $S && nohup python3 razum_service.py > $R/logs/razum.log 2>&1 &
sleep 2; curl -s --max-time 3 http://127.0.0.1:8790/health || echo "razum: не поднялся, см. $R/logs/razum.log"
# веб-мост (только если задан NOX_WEB_PORT): веб -> /api/turn -> разум :8790
if [ -n "${NOX_WEB_PORT:-}" ]; then pkill -f "razum/web_bridge.py" 2>/dev/null; cd $S && nohup python3 web_bridge.py > $R/logs/web_bridge.log 2>&1 & sleep 1; curl -s --max-time 3 http://127.0.0.1:$NOX_WEB_PORT/health; fi
