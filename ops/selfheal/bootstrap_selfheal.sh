#!/bin/bash
# Идемпотентный старт nox_selfheal. Откат: rollback_selfheal.sh. STOP владельца уважается.
cd /workspace/nox || exit 1
[ -e channel/STOP ] && { echo STOP; exit 0; }
D=/workspace/nox/ops/selfheal; mkdir -p $D /workspace/nox/state/selfheal
SRC=${1:-$D/nox_selfheal.py}
[ "$SRC" != "$D/nox_selfheal.py" ] && { [ -f $D/nox_selfheal.py ] && cp -p $D/nox_selfheal.py $D/nox_selfheal.py.bak_$(date +%s); cp -p "$SRC" $D/nox_selfheal.py; }
python3 -m py_compile $D/nox_selfheal.py || exit 2
NOX_SELFHEAL_DIR=/workspace/nox/state/selfheal python3 $D/nox_selfheal.py --selftest --save || exit 3
C=/etc/supervisor/conf.d/nox_selfheal.conf
[ -f $C ] && cp -p $C $C.bak_$(date +%s)
cat > $C <<CONF
[program:nox_selfheal]
command=nice -n 10 python3 -B -u $D/nox_selfheal.py
directory=/workspace/nox
autostart=true
autorestart=true
startretries=20
stdout_logfile=/workspace/nox/logs/nox_selfheal.log
redirect_stderr=true
CONF
supervisorctl reread && supervisorctl update nox_selfheal; sleep 3; supervisorctl status nox_selfheal
