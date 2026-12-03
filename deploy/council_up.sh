#!/bin/bash
# Быстро поднять консилиум: вписать советников в swap + обновить топологию. Без bringup/поллера (не виснет).
cd /workspace/nox 2>/dev/null || exit 1
PY=venv/bin/python; [ -x "$PY" ] || PY=python3
export NOX_BODY_URL="${NOX_BODY_URL:-http://127.0.0.1:8104}"
echo "== консилиум в swap (opus-35b, qwq, glm, coder, qwen3-30b, ctx) =="
bash control_repo/deploy/fix_cascade.sh 2>&1 | tail -6
echo "== топология из swap =="
"$PY" control_repo/deploy/razum/brain_boot.py 2>&1 | tail -2
"$PY" -c "import json;t=json.load(open('state/nox_topology.json'));a=t.get('advisors') or {};up=[k for k,v in a.items() if v.get('status')=='up'];print('СОВЕТНИКИ UP:',up);print('КРУПНЫЕ:',[k for k in up if any(x in k for x in ('opus','qwq','glm','coder','qwen3-30b','ctx'))])" 2>/dev/null
echo "== тест Совета (depth=3): кто ответил =="
A=$(curl -s -m200 -X POST localhost:8790/chat -H 'Content-Type: application/json' -d '{"q":"в чём смысл жизни, кратко но глубоко","source":"owner","depth":3}')
printf '%s' "$A" | "$PY" -c "import sys,json;d=json.load(sys.stdin);adv=d.get('advisors') or {};print('path:',d.get('path'));print('ответили:',adv.get('answered'));print('FINAL:',(d.get('final') or '')[:300])" 2>/dev/null || { echo '(сырой)'; printf '%s' "$A" | head -c 300; }
echo "COUNCIL_UP_DONE"
