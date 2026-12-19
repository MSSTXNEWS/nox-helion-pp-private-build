#!/bin/bash
cd /workspace/nox/swap
[ -e /workspace/nox/channel/STOP ] && { echo STOP; exit 0; }
restore(){ supervisorctl start nox_role_think >/dev/null 2>&1; }
trap restore EXIT
supervisorctl stop nox_role_think; sleep 5
nvidia-smi --query-gpu=memory.used --format=csv,noheader
sed 's/ttl: [0-9]*/ttl: 30/' nox_role_think.yaml 2>/dev/null | head -3 >/dev/null
[ -f nox_role_think.yaml ] || echo "no yaml (rolled back; regenerate)"
python3 - <<'PY'
import re
c=open('/etc/supervisor/conf.d/nox_role_think.conf').read()
cmd=re.search(r'^command=(.*)$',c,re.M).group(1).replace('--port 8110','--port ${PORT}')
open('/workspace/nox/swap/dbg_think.yaml','w').write("logLevel: debug\nlogToStdout: both\nhealthCheckTimeout: 300\nmodels:\n  tpro:\n    ttl: 30\n    cmd: |\n      "+cmd+"\n")
PY
nohup /workspace/nox/bin/llama-swap_284/llama-swap -config dbg_think.yaml -listen 127.0.0.1:18110 >dbg3.log 2>&1 &
P=$!; sleep 2
curl -s -m 150 http://127.0.0.1:18110/v1/chat/completions -H 'Content-Type: application/json' -d '{"model":"tpro","messages":[{"role":"user","content":"ок"}],"max_tokens":16}' | cut -c1-200; echo
kill $P; sleep 3; pkill -f "llama-swap.*18110"
grep -v "^$" dbg3.log | tail -25 | cut -c1-260
