# slot25: ПОЛНОЕ ВКЛЮЧЕНИЕ (делай всё и включай) последовательно: 1) чистка диска --apply (освободить место) 2) Playwright+Chromium в venv 3) full_enable с переключением веба на round-3 (6387bd7), стрим+параллельные советники.
# Веб в прод переключается ТОЛЬКО при PASS жёсткого смока (браузер+2 реальных хода), иначе остаётся текущий, авто-откат. Тело :8104 не трогается. Отчёт -> /status.html (control_reports/full_enable.txt).
cd /workspace/nox || exit 0
mkdir -p ops logs control_reports state/full_enable
cat > ops/full_run.sh <<'SH'
#!/bin/bash
cd /workspace/nox; R=/workspace/nox; D=/workspace/nox/control_repo/deploy; R2=control_reports/full_enable.txt
echo "===== ПОЛНЫЙ ЗАПУСК $(date -u +%FT%TZ) =====" >> "$R2"
if [ -f "$D/disk_cleanup.sh" ]; then
  echo "[1/3] disk_cleanup --apply ..." >> "$R2"
  NOX_DEPLOY_DIR="$D" timeout 1800 bash "$D/disk_cleanup.sh" --apply >> logs/disk_cleanup.txt 2>&1
  echo -n "диск после чистки: " >> "$R2"; df -h /workspace | tail -1 >> "$R2"
else echo "[1/3] нет disk_cleanup.sh — пропуск" >> "$R2"; fi
PY=/workspace/nox/venv/bin/python; [ -x "$PY" ] || PY=python3
echo "[2/3] playwright install ..." >> "$R2"
( "$PY" -m pip install -q playwright && "$PY" -m playwright install --with-deps chromium ) >> logs/install_playwright.log 2>&1
"$PY" -I -c 'from playwright.sync_api import sync_playwright; print("playwright OK")' >> "$R2" 2>&1 || echo "playwright НЕ встал -> веб останется текущим (s3 HOLD)" >> "$R2"
if [ -f "$D/nox_full_enable.sh" ]; then
  echo "[3/3] full_enable redesign=6387bd7 streaming par_adv ..." >> "$R2"
  RUN=state/full_enable/runner_$(date +%s).sh; cp -f "$D/nox_full_enable.sh" "$RUN"
  NOX_ENABLE_STREAMING=1 NOX_PAR_ADV=1 NOX_ENABLE_REDESIGN=1 NOX_REDESIGN_SHA=6387bd7 NOX_DEPLOY_DIR="$D" bash "$RUN" >> "$R2" 2>&1
else echo "[3/3] нет nox_full_enable.sh" >> "$R2"; fi
echo "===== ЗАВЕРШЕНО $(date -u +%FT%TZ) =====" >> "$R2"
SH
chmod +x ops/full_run.sh
pkill -f 'ops/full_run.sh' 2>/dev/null; sleep 1
nohup setsid bash ops/full_run.sh >/dev/null 2>&1 &
sleep 3; echo "полный запуск пошёл (чистка -> браузер -> включение+веб). Смотри /status.html"
