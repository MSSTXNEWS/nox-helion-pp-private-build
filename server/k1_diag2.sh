#!/bin/bash
# Только проверка: почему не проходит p03 и почему молчат две ветки. Ничего не меняет.
ROOT=${NOX_ROOT:-/workspace/nox}; cd "$ROOT" || exit 1
for s in STOP channel/STOP state/STOP; do [ -e "$s" ] && { echo "СТОП: $s"; exit 1; }; done
echo "== p03"; python3 -c 'import sympy,sys; print("sympy", sympy.__version__, sys.executable)' 2>&1 | tail -1
grep -n -A12 'cip_solvers' services/nox_core/nox_v122_meta_patch_factory_20.py | grep -iE 'sympy|import|subprocess|ok' | head -8
echo "== видеокарта"; nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.free --format=csv,noheader
for p in 8190 8128; do
  echo "== порт $p"
  for f in /proc/[0-9]*/cmdline; do c=$(tr '\0' ' ' < $f 2>/dev/null); case " $c " in *"--port $p "*|*"--port=$p "*) echo "$c" | grep -oE '(llama|vllm|python)[^ ]*|(-ngl|--n-gpu-layers|--gpu-layers|-c|--ctx-size|-t|--threads|--parallel|-np) [^ ]+' | tr '\n' ' '; echo; break;; esac; done
  python3 - $p <<'PY'
import json,sys,time,urllib.request
u=f'http://127.0.0.1:{sys.argv[1]}'
try:
    m=json.load(urllib.request.urlopen(u+'/v1/models',timeout=5))['data'][0]['id']
    b={'model':m,'messages':[{'role':'user','content':'Ответь одним словом: готов?'}],'max_tokens':32}
    t=time.time(); r=json.load(urllib.request.urlopen(urllib.request.Request(u+'/v1/chat/completions',json.dumps(b).encode(),{'Content-Type':'application/json'}),timeout=90))
    tm=r.get('timings') or {}
    print('ответ за',round(time.time()-t,1),'с; токенов/с',round(tm.get('predicted_per_second',0),1))
except Exception as e: print('ошибка',type(e).__name__,str(e)[:100])
PY
done
echo "== КОНЕЦ"
