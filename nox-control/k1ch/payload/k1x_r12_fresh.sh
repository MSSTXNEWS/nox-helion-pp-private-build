#!/bin/bash
P=/workspace/nox/web/pkg/server; T=$(date +%s)
grep -c 'time.time() - ts < 300' $P/web_server.py
cp $P/web_server.py /workspace/nox/swap/conf_backup/web_server.py.bak2_$T
sed -i 's/time.time() - ts < 300/time.time() - ts < 900/' $P/web_server.py
python3 -m py_compile $P/web_server.py || { cp /workspace/nox/swap/conf_backup/web_server.py.bak2_$T $P/web_server.py; echo ROLLED_BACK; exit 1; }
supervisorctl restart nox_web_server; sleep 8
curl -s -m5 http://127.0.0.1:8091/v7/health/routes | python3 -c "import json,sys;d=json.load(sys.stdin);r=d['routes'];import collections;print(collections.Counter(v['state'] for v in r.values()));print({k:v['state'] for k,v in r.items() if k.startswith('up:')})"
echo "rollback: cp /workspace/nox/swap/conf_backup/web_server.py.bak2_$T $P/web_server.py; supervisorctl restart nox_web_server"
