# slot175: NOX ЛИМФА — авто-очистка диска 24/7 (deploy/nox_lymph_daemon.py). Ставит supervisor-программу nox_lymph и канал №11 в nox_channels.
# По умолчанию DRY-RUN (state/lymph.json enabled=false): только план в control_reports/lymph.txt, ничего не удаляется. Обучение/ключи/деньги не трогаются.
cd /workspace/nox/control_repo 2>/dev/null && git fetch -q --depth 1 origin ops-activate 2>/dev/null && git reset -q --hard origin/ops-activate 2>/dev/null
cd /workspace/nox || exit 0
mkdir -p control_reports state
D=control_repo/deploy
for f in nox_lymph_daemon.py nox_lymph_install.py nox_channels_daemon.py; do
  [ -f "$D/$f" ] || { echo "HOLD: нет $D/$f (git pull ops-activate в control_repo)"; exit 0; }
  python3 -I -m py_compile "$D/$f" || { echo "HOLD: py_compile $f не прошёл"; exit 0; }
done
timeout 170 python3 -I "$D/nox_lymph_install.py" --from-slot > control_reports/lymph_install.txt 2>&1 < /dev/null
tail -n 20 control_reports/lymph_install.txt
echo "=== control_reports/lymph.txt ==="
head -c 3500 control_reports/lymph.txt 2>/dev/null || echo "lymph.txt ещё собирается (первый проход демона идёт в фоне)"
