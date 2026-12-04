#!/bin/bash
# Быстро поднять консилиум: вписать советников в swap + обновить топологию. Без bringup/поллера (не виснет).
cd /workspace/nox 2>/dev/null || exit 1
PY=/workspace/nox/venv/bin/python; [ -x "$PY" ] || PY=$(command -v python3)
export NOX_BODY_URL="${NOX_BODY_URL:-http://127.0.0.1:8104}"
# советники свопаются по очереди через RAM (llama-swap), поэтому бюджет большой — зовём всех, swap их чередует
NOX_GPU_TOTAL_GB="${NOX_GPU_TOTAL_GB:-$(nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits 2>/dev/null | head -1 | awk '{ if ($1>0) printf "%d",$1/1024 }')}"; : "${NOX_GPU_TOTAL_GB:=48}"   # реальный VRAM GPU (раньше было жёстко 200 при ~14.6 ГБ свободных)
export NOX_VRAM_GB="${NOX_VRAM_GB:-${NOX_GPU_TOTAL_GB:-48}}"
RZDIR=/workspace/nox/razum; [ -f "$RZDIR/razum_service.py" ] || RZDIR=/workspace/nox/deploy/razum
echo "== консилиум в swap (opus-35b, qwq, glm, coder, qwen3-30b, ctx) =="
bash control_repo/deploy/fix_cascade.sh 2>&1 | tail -6
echo "== топология из swap =="
"$PY" control_repo/deploy/razum/brain_boot.py 2>&1 | tail -2
"$PY" -c "import json;t=json.load(open('state/nox_topology.json'));a=t.get('advisors') or {};up=[k for k,v in a.items() if v.get('status')=='up'];print('СОВЕТНИКИ UP:',up);print('КРУПНЫЕ:',[k for k in up if any(x in k for x in ('opus','qwq','glm','coder','qwen3-30b','ctx'))])" 2>/dev/null
echo "== обновляю код мозга (smart_chat: список советников; common) и перезапускаю razum с VRAM-бюджетом $NOX_VRAM_GB =="
cp -f control_repo/deploy/razum/common.py "$RZDIR/common.py" 2>/dev/null
cp -f control_repo/deploy/razum/smart_chat.py "$RZDIR/smart_chat.py" 2>/dev/null
fuser -k 8790/tcp 2>/dev/null; sleep 1
( cd "$RZDIR" && NOX_BODY_URL="$NOX_BODY_URL" NOX_VRAM_GB="$NOX_VRAM_GB" NOX_ADVISOR_DEADLINE=220 nohup python3 razum_service.py > /workspace/nox/logs/razum.log 2>&1 & )
sleep 7
curl -s -m8 localhost:8790/health >/dev/null 2>&1 && echo "мозг поднят (VRAM=$NOX_VRAM_GB)" || echo "мозг не ответил, см. logs/razum.log"
echo "== тест Совета (depth=3): кто ответил =="
A=$(curl -s -m360 -X POST localhost:8790/chat -H 'Content-Type: application/json' -d '{"q":"в чём смысл жизни, кратко но глубоко","source":"owner","depth":3}')
printf '%s' "$A" | "$PY" -c "import sys,json;d=json.load(sys.stdin);adv=d.get('advisors') or {};print('path:',d.get('path'));print('ответили:',adv.get('answered'));print('FINAL:',(d.get('final') or '')[:300])" 2>/dev/null || { echo '(сырой)'; printf '%s' "$A" | head -c 300; }
echo "COUNCIL_UP_DONE"
