#!/bin/bash
# Ускоритель 1: (а) длинные вопросы со словом «сервер» идут в каскад; (б) Gemma 12B с процессора на видеокарту, если памяти хватает;
# (в) замер скорости и опись движков. Любой сбой = откат. Отчёт уходит на Диск.
ROOT=${NOX_ROOT:-/workspace/nox}; SUPD=${SUPD:-/etc/supervisor}; cd "$ROOT" || exit 1
for s in STOP channel/STOP state/STOP /run/nox/STOP; do [ -e "$s" ] && { echo "СТОП: $s"; exit 1; }; done
REP=$(mktemp /tmp/nox_speed.XXXXXX); exec > >(tee "$REP") 2>&1
echo "agent_id: OM-AI-001"
free(){ nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits 2>/dev/null | head -1 | tr -d ' '; }
up(){ for i in $(seq 1 ${3:-60}); do curl -sf -m 2 http://127.0.0.1:$1$2 >/dev/null && return 0; sleep 1; done; return 1; }

echo "== а) маршрут каскада"
F=services/nox_core/nox_v132_true_cascade_brain_synthesizer.py; B="$F.bak_$(date +%s)"; cp -p "$F" "$B" || exit 1
if python3 - "$F" <<'PY'
import sys,py_compile
p=sys.argv[1]; s=open(p,encoding='utf-8').read()
a='if hw_asked or mem_cmd or (not is_social'; b='if (hw_asked and not force_deep and len(q) < 80) or mem_cmd or (not is_social'
if b in s: print('уже исправлено'); sys.exit(3)
assert s.count(a)==1, f'мест: {s.count(a)}'
open(p,'w',encoding='utf-8').write(s.replace(a,b)); py_compile.compile(p,doraise=True); print('исправлено')
PY
then supervisorctl restart nox_micro_cortex_8126
  up 8126 /health 25 || { cp -p "$B" "$F"; supervisorctl restart nox_micro_cortex_8126; echo "ОТКАТ маршрута"; }
else [ $? = 3 ] || { cp -p "$B" "$F"; echo "маршрут не менял"; }; fi

echo "== б) Gemma на видеокарту"
FR=$(free); echo "свободно видеопамяти: ${FR:-?} МиБ"
mapfile -t HITS < <(grep -lE -- '8128' "$SUPD"/conf.d/*.conf "$SUPD"/*.conf services/*.sh services/*/*.sh bin/*.sh scripts/*.sh 2>/dev/null | xargs -r grep -lE -- '(-ngl|--n-gpu-layers|--gpu-layers)[ =]+0([^0-9]|$)' 2>/dev/null)
PID=""; for f in /proc/[0-9]*/cmdline; do a0=""; IFS= read -r -d "" a0 2>/dev/null <$f; [[ "$a0" == *llama-server* ]] || continue; c=$(tr "\0" " " 2>/dev/null <$f); case " $c " in *"--port 8128 "*) PID=${f#/proc/}; PID=${PID%/cmdline};; esac; done
NAME=""; p=$PID; ST=$(supervisorctl status 2>/dev/null)
while [ -n "$p" ] && [ "$p" != 1 ] && [ "$p" != 0 ]; do NAME=$(echo "$ST" | awk -v p="$p," '$2=="RUNNING" && $4==p{print $1}'); [ -n "$NAME" ] && break; p=$(awk '/^PPid/{print $2}' /proc/$p/status 2>/dev/null); done
echo "файлов запуска: ${#HITS[@]} ${HITS[*]} | служба: ${NAME:-не найдена}"
apply(){ if [[ "$1" == "$SUPD"* ]]; then supervisorctl reread; supervisorctl update "${NAME%%:*}"; else supervisorctl restart "$NAME"; fi; }
if [ -z "$FR" ] || [ "$FR" -lt 13000 ]; then echo "пропуск: нужно 13000 МиБ свободно (резерв 3 ГиБ)"
elif [ ${#HITS[@]} != 1 ] || [ -z "$NAME" ] || [ "$(grep -cE -- '(-ngl|--n-gpu-layers|--gpu-layers)[ =]+0([^0-9]|$)' "${HITS[0]}")" != 1 ] || [ "$(grep -c '^\[program:' "${HITS[0]}")" -gt 1 ]; then echo "пропуск: не уверен, что править. Ничего не менял"
else
  H=${HITS[0]}; HB="$H.bak_$(date +%s)"; cp -p "$H" "$HB"
  sed -i -E 's/((-ngl|--n-gpu-layers|--gpu-layers)[ =]+)0([^0-9]|$)/\1999\3/' "$H"; apply "$H"
  if up 8128 /health 90 && [ "$(free)" -ge 3072 ]; then echo "Gemma на видеокарте; свободно $(free) МиБ; копия $HB"
  else cp -p "$HB" "$H"; apply "$H"; up 8128 /health 90; echo "ОТКАТ Gemma: не поднялась или нарушен резерв"; fi
fi

echo "== в) скорость"
python3 - <<'PY'
import json,time,urllib.request
def post(u,b,to=90): return json.load(urllib.request.urlopen(urllib.request.Request(u,json.dumps(b,ensure_ascii=False).encode(),{'Content-Type':'application/json'}),timeout=to))
for port in (8104,8122,8127,8128,8190):
    try:
        m=json.load(urllib.request.urlopen(f'http://127.0.0.1:{port}/v1/models',timeout=5))['data'][0]['id']
        t=time.time(); r=post(f'http://127.0.0.1:{port}/v1/chat/completions',{'model':m,'messages':[{'role':'user','content':'Перечисли пять способов ускорить вывод модели.'}],'max_tokens':64,'chat_template_kwargs':{'enable_thinking':False}})
        print(port,m,'|',round(time.time()-t,1),'с | ток/с',round((r.get('timings') or {}).get('predicted_per_second',0),1))
    except Exception as e: print(port,'ошибка',type(e).__name__)
try:
    t=time.time(); c=post('http://127.0.0.1:8126/v1/true_cascade',{'query':'Как NOX за месяц стать умнее и быстрее на этом сервере? Дай глубокий разбор и вердикт.','force_deep':True},60)
    print('КАСКАД',c.get('mode'),'веток',len(c.get('branches_used') or []),'за',round(time.time()-t,1),'с')
    for k,v in (c.get('branches_diag') or {}).items(): print(' ',k,v.get('ok'),v.get('ms'),v.get('err') or '')
except Exception as e: print('каскад: ошибка',type(e).__name__)
PY
echo "== движки"
nvidia-smi --query-compute-apps=pid,used_memory --format=csv,noheader 2>/dev/null
for f in /proc/[0-9]*/cmdline; do c=$(tr '\0' ' ' 2>/dev/null <$f)
  case "$c" in *llama-server*|*"vllm serve"*|*vllm.entrypoints*) d=${f%/cmdline}; echo "pid ${d#/proc/}: $(echo "$c" | sed -E 's/(--(api-key|hf-token|token)[ =])[^ ]+/\1***/g' | cut -c1-600)";;esac; done
B1=$(for f in /proc/[0-9]*/cmdline; do c=$(tr '\0' ' ' 2>/dev/null <$f); case "$c" in *llama-server*--port*) readlink ${f%/cmdline}/exe;; esac; done | sort -u)
for b in $B1; do [[ "$b" == *llama* ]] && { echo "$b"; "$b" --version 2>&1 | head -2; echo "умеет: $("$b" --help 2>&1 | grep -oE -- '--(spec-type|flash-attn|cache-reuse|cache-type-k|ubatch-size|model-draft)' | sort -u | tr '\n' ' ')"; }; done
sleep 1
R=$(rclone --config secrets/drive_media_gdrive.conf listremotes 2>/dev/null | head -1)
rclone --config secrets/drive_media_gdrive.conf --drive-root-folder-id 1qIc7A6T-dcU2Gvo_dGPQEkg6_3CQLRnH copyto "$REP" "${R}TO_OM-AI-004 — OM-AI-001 — скорость $(date +%H%M).txt" 2>/dev/null && echo "отчёт отправлен на Диск" || echo "отчёт на Диск НЕ отправлен"
echo "== КОНЕЦ"
