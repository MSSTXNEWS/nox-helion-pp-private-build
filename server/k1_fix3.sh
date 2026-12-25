#!/bin/bash
# Каскад до 5 с под настоящий код v136: копия -> правка -> синтаксис -> перезапуск только nox_micro_cortex_8126 -> замер. При сбое откат.
ROOT=${NOX_ROOT:-/workspace/nox}; cd "$ROOT" || exit 1
for s in STOP channel/STOP state/STOP /run/nox/STOP; do [ -e "$s" ] && { echo "СТОП: $s"; exit 1; }; done
F=services/nox_core/nox_v132_true_cascade_brain_synthesizer.py
B="$F.bak_$(date +%s)"; cp -p "$F" "$B" || exit 1
python3 - "$F" <<'PY' || { cp -p "$B" "$F"; echo "ПРАВКА НЕ ПРИМЕНЕНА"; exit 1; }
import sys,py_compile
p=sys.argv[1]; s=open(p,encoding='utf-8').read()
if '# FAST6' in s: print('уже исправлено'); sys.exit(0)
def sub(old,new,n=1):
    global s
    assert s.count(old)==n, f'ожидал {n}, нашёл {s.count(old)}: {old[:60]}'
    s=s.replace(old,new)
sub("body = _jd({'model': mdl,","body = _jd({**({'chat_template_kwargs': {'enable_thinking': False}} if port in (8190, 6020) else {}), 'model': mdl,")
sub("msg.get('content') or msg.get('reasoning_content') or ''","msg.get('content') or ''")
sub("'text': txt[:220]","'text': txt[:1200]")
sub("q[:220], 32, 2.2)","q[:600], 96, 4.5)")
# 8127 — это llama-swap с выгруженными моделями; Gemma на процессоре 10 с. Вместо них Qwen3-30B на карте и LFM2.
sub("8127, ('lfm2', 'coder', 'qwen')","6020, ('qwen3', 'default')")
sub("q[:220], 32, 2.4)","q[:600], 128, 4.5)")
sub("8128, ('gemma', 'default')","5808, ('lfm2', 'default')")
sub("q[:180], 18, 2.6)","q[:400], 48, 4.5)")
sub("q[:220], 28, 2.4)","q[:600], 128, 4.5)")
sub("timeout=3.2)","timeout=4.8)")
sub("DEADLINE_2.7S","DEADLINE_4.8S",4)
sub("[:160] + '}'","[:1000] + '}'")
sub("synth_brief[:1400]","synth_brief[:6000]")
for a,b in (('cpu_code_8127','gpu_body_6020'),('ram_gemma12b_8128','cpu_lfm_5808')): s=s.replace(a,b)
s+='\n# FAST6\n'
open(p,'w',encoding='utf-8').write(s); py_compile.compile(p,doraise=True); print('правка применена')
PY
up(){ for i in $(seq 1 20); do curl -sf -m 2 http://127.0.0.1:8126/health >/dev/null && return 0; sleep 1; done; return 1; }
supervisorctl restart nox_micro_cortex_8126
if ! up; then cp -p "$B" "$F"; supervisorctl restart nox_micro_cortex_8126; echo "ОТКАТ: 8126 не поднялся"; exit 1; fi
echo "копия: $B"
O=/tmp/nox_cascade_after.txt
python3 - <<'PYA' | tee $O
import json,time,urllib.request
def post(q):
    b=json.dumps({'query':q,'force_deep':True},ensure_ascii=False).encode()
    return json.load(urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:8126/v1/true_cascade',b,{'Content-Type':'application/json'}),timeout=30))
for q in ('Сравни две стратегии ускорения NOX на этом сервере и дай вердикт.','Как NOX за месяц стать умнее? Причины, риски, план.'):
    try:
        t=time.time(); c=post(q)
        print('каскад:',c.get('mode'),'веток',len(c.get('branches_used') or []),'из 4, за',round(time.time()-t,1),'с')
        for k,v in (c.get('branches_diag') or {}).items(): print(' ',k,v.get('ok'),v.get('ms'),v.get('err') or '')
    except Exception as e: print('ошибка',type(e).__name__,str(e)[:150])
PYA
CFG=secrets/drive_media_gdrive.conf; REM=$(rclone --config $CFG listremotes 2>/dev/null | head -1)
rclone --config $CFG --drive-root-folder-id 1qIc7A6T-dcU2Gvo_dGPQEkg6_3CQLRnH copyto $O "${REM}TO_OM-AI-004 — OM-AI-001 — каскад после $(date +%H%M).txt" 2>/dev/null && echo "отправлено на Диск" || echo "на Диск НЕ отправлено"
echo "== КОНЕЦ"
