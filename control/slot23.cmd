# slot23: (1) развернуть НОВУЮ веб-сборку (web-live-redesign) в раздел /new/ на served-вебе — вживую на реальном каскаде, БЕЗ замены текущего чата (ты смотришь и решаешь);
#         (2) перезапустить скачанные модели (cgroup-безопасный загрузчик); (3) прогнать самотест каскада, результат -> control_reports/full_enable.txt (виден на /status.html).
cd /workspace/nox || exit 0
REPO=https://github.com/MSSTXNEWS/nox-helion-pp-private-build
WD=$(ls -d /workspace/nox/webserve 2>/dev/null | head -1)
[ -d "$WD" ] || WD=$(dirname "$(find /workspace/nox -maxdepth 3 -name index.html 2>/dev/null | grep -iE 'webserve|web-live|rezonans|serve' | head -1)" 2>/dev/null)
[ -d "$WD" ] || WD=/workspace/nox/pub
mkdir -p "$WD" state/load_models logs control_reports
# (1) новая веб-сборка в /new/
rm -rf "$WD/new.tmp" 2>/dev/null
git clone --depth 1 -b web-live-redesign "$REPO" "$WD/new.tmp" 2>&1 | tail -1
if [ -f "$WD/new.tmp/index.html" ]; then rm -rf "$WD/new"; mv "$WD/new.tmp" "$WD/new"; echo "НОВАЯ сборка -> $WD/new (открой /new/ на Резонансе)"; else echo "клон web-live-redesign не удался"; fi
# (2) перезапуск скачанных моделей (только процессы загрузчика; тело :8104 не трогаем)
pkill -f 'state/load_models/runner_' 2>/dev/null; pkill -f 'deploy/load_all_models\.py' 2>/dev/null; sleep 2
if [ -f control_repo/deploy/load_all_models.sh ]; then
  RUN=state/load_models/runner_$(date +%s).sh; cp -f control_repo/deploy/load_all_models.sh "$RUN"
  NOX_ROOT=/workspace/nox NOX_DEPLOY_DIR=/workspace/nox/control_repo/deploy NOX_LOAD_HEAVY=0 NOX_LOAD_GPU_TIER=0 nohup setsid bash "$RUN" >> logs/load_all_models.run.log 2>&1 < /dev/null &
  echo "загрузчик моделей перезапущен (cgroup-safe, RAM)"
else echo "нет load_all_models.sh"; fi
# (3) самотест каскада -> в отчёт, виден на /status.html
if [ -f control_repo/deploy/fix_cascade_reliable.sh ]; then
  ( echo "===== ПРОВЕРКА КАСКАДА $(date -u +%FT%TZ) ====="; NOX_STREAM=0 bash control_repo/deploy/fix_cascade_reliable.sh 2>&1 | tail -45 ) >> control_reports/full_enable.txt 2>&1 &
  echo "самотест каскада запущен (d2/d3), результат -> /status.html"
else echo "нет fix_cascade_reliable.sh"; fi
sleep 3; echo "slot23 готов: /new/ сборка + модели + каскад"
