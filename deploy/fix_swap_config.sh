#!/bin/bash
# Находит РЕАЛЬНЫЙ конфиг llama-swap (который читает служба nox_llama_swap), вписывает в него крупных советников и перезапускает.
# Причина бага: служба предсуществующая, её --config != serve/llama-swap.yaml, поэтому правки fix_cascade не доходили.
cd /workspace/nox 2>/dev/null || exit 1
PY=/workspace/nox/venv/bin/python; [ -x "$PY" ] || PY=python3

echo "== 1) ищу реальный --config из запущенного процесса llama-swap =="
PROC=$(ps -eo args 2>/dev/null | grep '[l]lama-swap' | head -1)
echo "процесс: ${PROC:0:200}"
CFG=$(printf '%s' "$PROC" | grep -oE '(\-\-config|\-config|\-c)[= ]+[^ ]+\.ya?ml' | grep -oE '[^ =]+\.ya?ml' | head -1)
# из supervisor-конфига, если из процесса не вышло
[ -z "$CFG" ] && CFG=$(grep -rhoE '[^ ="]+\.ya?ml' /etc/supervisor* 2>/dev/null | grep -i 'swap\|llama' | head -1)
# дефолт
[ -z "$CFG" ] && CFG="/workspace/nox/serve/llama-swap.yaml"
echo "РЕАЛЬНЫЙ КОНФИГ llama-swap: $CFG"
[ -f "$CFG" ] || { echo "!! файла нет: $CFG"; CFG="/workspace/nox/serve/llama-swap.yaml"; echo "фоллбек -> $CFG"; }

echo "== 2) вписываю советников в $CFG (+ зеркалю в serve/llama-swap.yaml) =="
NOX_SWY="$CFG" $PY - "$CFG" <<'P'
import yaml,shutil,time,glob,sys,os
targets=[sys.argv[1]]
alt="/workspace/nox/serve/llama-swap.yaml"
if alt not in targets and os.path.exists(alt): targets.append(alt)
AS="/workspace/nox/ops/advisor_serve.sh"
def one(g):
    r=sorted(glob.glob(g),key=lambda p:-os.path.getsize(p)); return r[0] if r else None
def E(p,b=None,ctx=16384):
    rb=" --reasoning-budget %d"%b if b else ""
    return {"cmd":"%s --host 127.0.0.1 --port ${PORT} -m %s -c %d --parallel 1 -fa on --jinja%s"%(AS,p,ctx,rb),"proxy":"http://127.0.0.1:${PORT}","ttl":300}
BIG={"adv-opus-35b":("models/big/council/huihui-opus-35b/*.gguf",8192),"adv-glm-47":("models/big/council/glm-4.7-flash/*.gguf",None),"adv-coder-30b":("models/agents/qwen3coder30b/*.gguf",None),"adv-qwen3-30b-a3b":("models/subcores/qwen3-30b-a3b-instruct/*.gguf",4096),"adv-qwq-32b":("models/warm/qwq-32b/*.gguf",8192),"adv-qwen3-32b":("models/warm/qwen3-32b/*.gguf",4096),"ctx-14b-1m":("models/context/qwen25-14b-1m/*.gguf",None)}
for SW in targets:
    try: cfg=yaml.safe_load(open(SW)) or {}
    except Exception as e: print("  пропуск",SW,"(",e,")"); continue
    if not isinstance(cfg,dict): cfg={}
    shutil.copy(SW,SW+".bak_realcfg_%d"%int(time.time()))
    m=cfg.setdefault("models",{}); n=0
    for name,(g,b) in BIG.items():
        p=one("/workspace/nox/"+g)
        if p: m[name]=E(p,b); n+=1
    for k,v in list(m.items()):
        if isinstance(v,dict) and "cmd" in v and "proxy" not in v: v["proxy"]="http://127.0.0.1:${PORT}"
    yaml.safe_dump(cfg,open(SW,"w"),allow_unicode=True,sort_keys=False)
    print("  %s -> моделей %d (крупных добавлено %d)"%(SW,len(m),n))
P

echo "== 3) перезапуск llama-swap =="
supervisorctl stop nox_llama_swap 2>/dev/null; pkill -9 -f 'bin/llama-swap' 2>/dev/null; sleep 5
supervisorctl start nox_llama_swap 2>/dev/null; sleep 8
supervisorctl status nox_llama_swap 2>/dev/null

echo "== 4) swap ТЕПЕРЬ отдаёт =="
curl -s -m12 http://127.0.0.1:8200/v1/models | $PY -c "import sys,json;d=json.load(sys.stdin).get('data',[]);print(len(d),'шт:',', '.join(x['id'] for x in d))" 2>/dev/null || echo "swap молчит"

echo "== 5) топология + перезапуск мозга (VRAM=200) + тест Совета =="
export NOX_BODY_URL=http://127.0.0.1:8104 NOX_VRAM_GB=200 NOX_ADVISOR_DEADLINE=220
$PY control_repo/deploy/razum/brain_boot.py >/dev/null 2>&1
$PY -c "import json;t=json.load(open('state/nox_topology.json'));a=t.get('advisors') or {};print('советники UP:',[k for k,v in a.items() if v.get('status')=='up'])" 2>/dev/null
RZDIR=/workspace/nox/razum; [ -f "$RZDIR/razum_service.py" ] || RZDIR=/workspace/nox/deploy/razum
fuser -k 8790/tcp 2>/dev/null; sleep 1
( cd "$RZDIR" && nohup "$PY" razum_service.py > /workspace/nox/logs/razum.log 2>&1 & )
sleep 8
A=$(curl -s -m360 -X POST localhost:8790/chat -H 'Content-Type: application/json' -d '{"q":"в чём смысл жизни, кратко но глубоко","source":"owner","depth":3}')
printf '%s' "$A" | $PY -c "import sys,json;d=json.load(sys.stdin);adv=d.get('advisors') or {};print('path   :',d.get('path'));print('ОТВЕТИЛИ:',adv.get('answered'));print('ОТВЕТ  :',(d.get('final') or '')[:280])" 2>/dev/null || { echo '(сырой)'; printf '%s' "$A" | head -c 280; }
echo "FIX_SWAP_DONE"
