#!/bin/bash
# selfloop 3.3: шина + реестр компонентов + автоперехват (без остановки чужих процессов)
ROOT=${NOX_ROOT:-/workspace/nox}; ST=$ROOT/staging; D=$ST/selfloop; P=$(dirname "$0")
mkdir -p $D $ST/bus && cd $D || exit 1
for f in selfloop.py selfloop_bus.py; do cp $P/$f $D/$f; done
python3 -m py_compile selfloop.py selfloop_bus.py && echo COMPILE_OK || { echo COMPILE_FAIL; exit 1; }
cat > $D/selfloop_takeover.sh <<'EOS'
#!/bin/bash
# Повторяет запуск selfloop --loop. Пока жив прежний лидер (flock) — код возврата 3, ждём 60 с.
# Как только старый процесс завершён (владельцем) — этот берёт блокировку сам. Код 0 (маяк STOP) — выходим.
cd "$(dirname "$0")" || exit 1
echo $$ > selfloop_takeover.pid
while true; do
  nice -n 19 python3 selfloop.py --loop >> selfloop_takeover.log 2>&1
  rc=$?
  [ $rc -eq 0 ] && break
  sleep 60
done
EOS
chmod +x selfloop_takeover.sh
if [ -f selfloop_takeover.pid ] && ps -p "$(cat selfloop_takeover.pid)" >/dev/null 2>&1; then
  echo "takeover уже запущен pid=$(cat selfloop_takeover.pid)"
else
  ( exec nohup ./selfloop_takeover.sh > /dev/null 2>&1 < /dev/null ) > /dev/null 2>&1 < /dev/null &
  sleep 3; echo "takeover запущен pid=$(cat selfloop_takeover.pid 2>/dev/null)"
fi
echo "--- процессы"; ps -eo pid,etimes,args | grep -E "selfloop" | grep -v grep | cut -c1-120
echo "--- лог"; tail -3 selfloop_takeover.log 2>/dev/null
echo "--- шина staging"; ls -la $ST/bus 2>/dev/null | head
python3 - <<'EP'
import sys; sys.path.insert(0,'.')
import selfloop as s, selfloop_bus as b
c=s.Cfg(); print(b.cycle_hook(c))
EP
D2=$ST/receipts; python3 -c "
import json,glob,os
r=sorted(glob.glob('$D2/V92-*.json')+glob.glob('$D2/V33-*.json'))
print(len(r))"
