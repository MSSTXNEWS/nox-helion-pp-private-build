# slot34: NOX BRINGUP ALL — мегаскрипт deploy/nox_bringup_all.py (аудит -> фундамент -> фикс мозга+самотест -> nox_full_enable -> 24/7 supervisor -> догон -> финал).
# Слот КОРОТКИЙ (таймаут 900с): цикл живёт в фоне (nohup setsid), переживает reset/конец слота. Прогресс: control_reports/bringup.txt; инвентарь: control_reports/bringup_inventory.txt.
# Обучение OFF; ничего не удаляется; ключи/деньги не трогаются; саморабота = стейджинг; веб — только через web_smoke + автооткат.
cd /workspace/nox || exit 0
mkdir -p ops control_reports state
cp -f control_repo/deploy/nox_bringup_all.py ops/nox_bringup_all.py
echo "=== slot34: BRINGUP ALL ==="
if pgrep -f "[n]ox_bringup_all.py --apply" >/dev/null; then echo "уже идёт (pid $(pgrep -f '[n]ox_bringup_all.py --apply' | head -1)) — повторно не запускаю"
else
  echo "# --- запуск $(date -u +%FT%TZ) repo=$(git -C control_repo rev-parse --short HEAD) ---" >> control_reports/bringup.txt
  NOX_DEPLOY_DIR=/workspace/nox/control_repo/deploy nohup setsid python3 -I ops/nox_bringup_all.py --apply >> control_reports/bringup.txt 2>&1 < /dev/null &
  sleep 5; echo "запущено в фоне pid=$(pgrep -f '[n]ox_bringup_all.py --apply' | head -1)"
fi
tail -n 12 control_reports/bringup.txt
