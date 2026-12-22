#!/bin/bash
echo "--- real /api/turn (message)"
curl -s -m 90 -X POST http://127.0.0.1:8091/api/turn -H 'Content-Type: application/json' -d '{"conversation_id":"panelchk1","message":"Ответь одним словом: готов?","text":"Ответь одним словом: готов?","mode":"auto"}' | head -c 900
echo; echo "--- selfloop/fi procs"
ps -eo pid,etimes,args | grep -E "selfloop|fetch_integrate|nox_tuner|nox_sysbus" | grep -v grep | cut -c1-150
echo "--- selfloop ver on disk"; grep -m2 -n "VERSION\|v3\." /workspace/nox/staging/selfloop/selfloop.py | head -3
echo "--- last receipts"; ls -t /workspace/nox/staging/receipts | head -5
echo "--- bus OFF"; ls -la /workspace/nox/state/bus/OFF; head -c 300 /workspace/nox/state/bus/OFF
