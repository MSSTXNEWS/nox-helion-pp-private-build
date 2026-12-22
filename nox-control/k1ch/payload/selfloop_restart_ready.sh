#!/bin/bash
# Запускать ТОЛЬКО после того, как владелец/лидер сам сделал kill 836054 931716.
# Скрипт не убивает процессы — он проверяет, что они мертвы, и только тогда стартует v3.2.
set -e
for pid in 836054 931716; do
  if kill -0 "$pid" 2>/dev/null; then
    echo "HOLD: pid $pid ещё жив — владелец не завершил старый процесс, запуск отменён"
    exit 1
  fi
done
D=/workspace/nox/staging/selfloop
( cd "$D" && exec nohup nice -n 19 python3 selfloop.py --loop > selfloop_v32.log 2>&1 < /dev/null ) > /dev/null 2>&1 < /dev/null &
( cd "$D" && exec nohup nice -n 19 python3 fetch_integrate.py --loop > fetch_integrate_v12.log 2>&1 < /dev/null ) > /dev/null 2>&1 < /dev/null &
sleep 3
ps -eo pid,etimes,args | grep -E "selfloop.py --loop|fetch_integrate.py --loop" | grep -v grep
grep -m1 "VERSION" "$D/selfloop.py"
echo DONE
