#!/bin/bash
# Загрузка наборов, затем конвейер с перезапуском после сбоя. Запускать через nohup.
set -u
D=/workspace/zor-9b
cd "$D/conveyor" || exit 1
python3 -c 'import pyarrow' 2>/dev/null || python3 -m pip install -q --target "$D/pylib" pyarrow
export PYTHONPATH="$D/pylib${PYTHONPATH:+:$PYTHONPATH}"
exec 9>"$D/conveyor.lock"
flock -n 9 || { echo "уже запущен"; exit 0; }
until python3 get_data.py --root "$D/data"; do echo "повтор загрузки"; sleep 120; done
while [ ! -e "$D/data/PAUSE" ]; do
  python3 conveyor.py --root "$D/data" --sandbox-dir "$D/conveyor/exam" && break
  echo "конвейер упал, перезапуск через 30 с"; sleep 30
done
