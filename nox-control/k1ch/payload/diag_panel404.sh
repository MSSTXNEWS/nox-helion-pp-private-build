#!/bin/bash
W=/workspace/nox/web/site
echo "== site"; ls -la --time-style=+%H:%M:%S $W | head -30
echo "== panel dirs"; ls -d --time-style=+%H:%M:%S $W/panel* 2>/dev/null
echo "== files in panel"; ls $W/panel 2>/dev/null | head -30
for u in / index.html panel/ panel/panel.html; do echo "$u $(curl -s -o /dev/null -w %{http_code} http://127.0.0.1:8091/$u)"; done
echo "== listener"; ss -ltnp 2>/dev/null | grep -E ':8091' | cut -c1-200
PID=$(ss -ltnp 2>/dev/null | grep ':8091 ' | grep -oE 'pid=[0-9]+' | head -1 | cut -d= -f2)
[ -n "$PID" ] && { ps -o pid,etimes,args -p $PID | cut -c1-200; ls -l /proc/$PID/cwd; }
echo "== recent receipts web"; ls -t /workspace/nox/staging/receipts /workspace/nox/state 2>/dev/null | grep -iE "WEB-|deploy" | head -5
echo "== loops"; ps -eo pid,etimes,args | grep -E "selfloop|fetch_integrate" | grep -v grep | cut -c1-110
