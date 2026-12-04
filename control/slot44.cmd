# slot44: ЦЕПОЧКА разгрузить -> догрузить мапнутые модели на диск -> GPU-тир on-demand (deploy/nox_sequence.py). Обучение OFF, веса не удаляются, gpt-oss-120b не качается.
# Длинное идёт в фоне (nohup setsid), flock state/sequence.lock внутри. Итог: control_reports/sequence.txt.
cd /workspace/nox || exit 0
mkdir -p control_reports state logs
S=control_repo/deploy/nox_sequence.py
[ -f "$S" ] || { echo "HOLD: нет $S (git pull ops-activate в control_repo)"; exit 0; }
python3 -m py_compile "$S" || { echo "HOLD: py_compile не прошёл"; exit 0; }
if pgrep -f "[n]ox_sequence.py" >/dev/null; then echo "sequence жив pid=$(pgrep -f '[n]ox_sequence.py' | head -1)"
else nohup setsid python3 -I "$S" > control_reports/sequence.run.log 2>&1 < /dev/null & sleep 3; echo "sequence запущен"; fi
tail -12 control_reports/sequence.txt 2>/dev/null
