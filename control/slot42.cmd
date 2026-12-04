# slot42: ИНТЕГРАТОР — 10 потоков [t01..t10]: инвентарь (модели/код/self-код нокса), докачка, RAM по бюджету, службы, порты, проверка+smoke self-кода (стейджинг, живое НЕ трогает). Обучение OFF. Слот выходит быстро.
cd /workspace/nox || exit 0
mkdir -p ops control_reports state logs
cp -f control_repo/deploy/nox_integrator.py ops/nox_integrator.py
echo "=== slot42: INTEGRATOR $(date -u +%FT%TZ) ==="
if pgrep -f "[n]ox_integrator.py --apply" >/dev/null; then echo "integrator жив pid=$(pgrep -f '[n]ox_integrator.py --apply' | head -1)"
else
  echo "# --- slot42 запуск $(date -u +%FT%TZ) ---" >> control_reports/integrator.txt
  NOX_DEPLOY_DIR=/workspace/nox/control_repo/deploy nohup setsid python3 -I ops/nox_integrator.py --apply >> control_reports/integrator.txt 2>&1 < /dev/null &
  sleep 3; echo "integrator запущен pid=$(pgrep -f '[n]ox_integrator.py --apply' | head -1)"
fi
tail -15 control_reports/integrator.txt
