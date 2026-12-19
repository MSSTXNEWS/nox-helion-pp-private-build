#!/bin/bash
P=/workspace/nox/web/pkg/server; T=$(date +%s)
[ -e /workspace/nox/channel/STOP ] && { echo STOP; exit 0; }
[ -f /tmp/web_server.py.k1x ] || { echo no_dry; exit 1; }
python3 -m py_compile /tmp/web_server.py.k1x || exit 1
cp $P/web_server.py /workspace/nox/swap/conf_backup/web_server.py.bak_$T; echo bak=$T
cp /tmp/web_server.py.k1x $P/web_server.py; sha256sum $P/web_server.py | cut -c1-16
supervisorctl restart nox_web_server; sleep 8
PID=$(supervisorctl status nox_web_server | sed -n 's/.*pid \([0-9]*\).*/\1/p'); echo pid=$PID
PORTS=$(ss -ltnp | grep "pid=$PID," | awk '{print $4}' | sed 's/.*://' | tr '\n' ' '); echo ports=$PORTS
for pt in $PORTS; do echo "$pt $(curl -s -m5 -o /tmp/hr.json -w '%{http_code}' http://127.0.0.1:$pt/v7/health/routes) $(head -c 400 /tmp/hr.json)"; done
echo "v7health=$(curl -s -m5 -o /dev/null -w '%{http_code}' http://127.0.0.1:${PORTS%% *}/v7/health)"
echo "rollback: cp /workspace/nox/swap/conf_backup/web_server.py.bak_$T $P/web_server.py; supervisorctl restart nox_web_server"
