#!/bin/bash
# 1) доставить решатели для p03 (sympy BSD, z3-solver MIT, duckdb MIT). 2) замерить две медленные ветки. Службы не перезапускает.
ROOT=${NOX_ROOT:-/workspace/nox}; cd "$ROOT" || exit 1
for s in STOP channel/STOP state/STOP; do [ -e "$s" ] && { echo "СТОП: $s"; exit 1; }; done
PYS="$(command -v python3)"
for n in nox_web_server nox_micro_cortex_8126; do
  pid=$(supervisorctl pid $n 2>/dev/null)
  [[ "$pid" =~ ^[1-9][0-9]*$ ]] && { p=$(tr '\0' '\n' < /proc/$pid/cmdline | head -1); case "$p" in *python*) PYS="$PYS $p";; esac; }
done
for py in $(printf '%s\n' $PYS | sort -u); do
  echo "== $py"
  for m in sympy:sympy z3:z3-solver duckdb:duckdb; do
    "$py" -c "import ${m%:*}" 2>/dev/null && { echo "${m%:*}: есть"; continue; }
    "$py" -m pip install -q "${m#*:}" 2>&1 | tail -2
    "$py" -c "import ${m%:*}" 2>/dev/null && echo "${m%:*}: поставлен" || echo "${m%:*}: НЕ поставлен"
  done
done
echo "== проверки 20"; timeout 90 python3 services/nox_core/nox_v122_meta_patch_factory_20.py all 2>/dev/null | python3 -c '
import json,sys
try:
    d=json.load(sys.stdin); r=d.get("results") or []
    r=list(r.values()) if isinstance(r,dict) else r
    print("итог:",sum(1 for x in r if x.get("ok")),"/",len(r))
except Exception as e: print("не разобрал:",type(e).__name__)'
python3 - <<'PY'
import json,time,urllib.request
q='Сравни две стратегии масштабирования NOX на месяц и дай вердикт.'
for port,n,sysp in ((8190,110,'Ты стратег (T-pro). Дай суть и жёсткий приоритет за 3 строки без воды.'),(8128,96,'Ты живое ядро ясности и смысла Нокса (Gemma-3). Сформулируй человеческий фокус и главный тезис за 3 строки.')):
    u=f'http://127.0.0.1:{port}'; print('== ветка',port)
    try:
        s=json.load(urllib.request.urlopen(u+'/slots',timeout=4)); print('слоты занято',sum(1 for x in s if x.get('is_processing')),'из',len(s))
    except Exception as e: print('слоты: нет данных')
    try:
        m=json.load(urllib.request.urlopen(u+'/v1/models',timeout=4))['data'][0]['id']
        b={'model':m,'messages':[{'role':'system','content':sysp},{'role':'user','content':q}],'max_tokens':n,'temperature':0.35}
        t=time.time(); r=json.load(urllib.request.urlopen(urllib.request.Request(u+'/v1/chat/completions',json.dumps(b).encode(),{'Content-Type':'application/json'}),timeout=60))
        c=r['choices'][0]; g=c['message']; tm=r.get('timings') or {}
        print('ответ за',round(time.time()-t,1),'с | токенов',r.get('usage',{}).get('completion_tokens'),'| ток/с',round(tm.get('predicted_per_second',0),1),'| текст',len(g.get('content') or ''),'зн. | размышления',len(g.get('reasoning_content') or ''),'зн. |',c.get('finish_reason'))
    except Exception as e: print('ошибка',type(e).__name__,str(e)[:100])
PY
echo "== КОНЕЦ"
