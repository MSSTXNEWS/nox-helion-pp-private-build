#!/bin/bash
# Советник падал: я форсировал -ngl 999 -> llama.cpp не ужимал под свободную VRAM -> OOM (не хватало 140МБ).
# Фикс: НЕ форсируем -ngl — llama.cpp сам подберёт слои под свободную память (overflow на CPU). Советник загрузится.
cd /workspace/nox 2>/dev/null || exit 1
PY=/workspace/nox/venv/bin/python; [ -x "$PY" ] || PY=python3
BIN=/workspace/nox/bin/llama-server; [ -x "$BIN" ] || BIN=$(command -v llama-server)

echo "== 1) advisor_serve.sh: авто-подбор слоёв (без форса -ngl/-fa/--no-mmap) =="
cp -f ops/advisor_serve.sh ops/advisor_serve.sh.bak_$(date +%s) 2>/dev/null
cat > ops/advisor_serve.sh <<WRAP
#!/bin/bash
# Советник под llama-swap. НЕ форсируем -ngl -> llama.cpp авто-подбор под свободную VRAM; этот билд не берёт --no-mmap/-fa.
BIN="$BIN"
args=(); skip=0
for a in "\$@"; do
  case "\$a" in
    -fa) skip=1; continue;;
    -ngl|--n-gpu-layers|--gpu-layers) skip=1; continue;;
    --no-mmap|--mmap) continue;;
  esac
  if [ "\$skip" = 1 ]; then skip=0; continue; fi
  args+=("\$a")
done
exec "\$BIN" "\${args[@]}"
WRAP
chmod +x ops/advisor_serve.sh

echo "== 2) освобождаю VRAM по-настоящему: STOP служб-потребителей (не kill — иначе респавн) =="
for s in nox_studii studii nox_sensorium nox_functions nox_models nox_flux nox_comfy nox_voice nox_media; do
  supervisorctl stop "$s" 2>/dev/null | grep -v 'no such'
done
# студийные llama-server не под swap и не тело — снять (они относятся к студиям)
sleep 3
echo "VRAM:"; nvidia-smi --query-gpu=memory.used,memory.free --format=csv,noheader 2>/dev/null

echo "== 3) заново вписываю советников (конфиг мог откатиться) + чищу cmd от --no-mmap/-fa/-ngl =="
bash control_repo/deploy/fix_cascade.sh >/dev/null 2>&1
$PY - <<'P'
import yaml,re
SW="/workspace/nox/serve/llama-swap.yaml"
cfg=yaml.safe_load(open(SW)) or {}; m=cfg.get("models",{})
for k,v in m.items():
    if isinstance(v,dict) and "cmd" in v:
        c=v["cmd"]; c=re.sub(r"\s--no-mmap","",c); c=re.sub(r"\s-fa\s+\S+","",c); c=re.sub(r"\s-ngl\s+\d+","",c)
        v["cmd"]=c
yaml.safe_dump(cfg,open(SW,"w"),allow_unicode=True,sort_keys=False)
print("моделей в конфиге:",len(m))
P
supervisorctl restart nox_llama_swap 2>/dev/null; sleep 6

echo "== 4) прямой запуск A3B советника с АВТО-подбором слоёв (без -ngl) =="
M=$(ls -S models/subcores/qwen3-30b-a3b-instruct/*.gguf 2>/dev/null | head -1)
timeout 90 "$BIN" -m "$M" --host 127.0.0.1 --port 8137 -c 4096 >/tmp/adv3.log 2>&1 &
sleep 70
if curl -s -m8 http://127.0.0.1:8137/health >/dev/null 2>&1; then
  echo "ПРЯМОЙ ЗАПУСК: ✅ СОВЕТНИК ЗАГРУЗИЛСЯ (авто-подбор сработал)"
  grep -iE 'offloaded|layers|CPU buffer|CUDA0 buffer' /tmp/adv3.log | tail -4
else
  echo "ПРЯМОЙ ЗАПУСК: ❌"; grep -iE 'out of memory|cudaMalloc|error|offloaded|layers' /tmp/adv3.log | tail -8
fi
fuser -k 8137/tcp 2>/dev/null; sleep 3

echo "== 5) топология + мозг + тест Совета =="
export NOX_BODY_URL=http://127.0.0.1:8104 NOX_VRAM_GB=24 NOX_ADVISOR_DEADLINE=240 NOX_SVOD_GRACE=60
$PY control_repo/deploy/razum/brain_boot.py >/dev/null 2>&1
$PY -c "import json;t=json.load(open('state/nox_topology.json'));a=t.get('advisors') or {};print('советники UP:',[k for k,v in a.items() if v.get('status')=='up'])" 2>/dev/null
RZDIR=/workspace/nox/razum; [ -f "$RZDIR/razum_service.py" ] || RZDIR=/workspace/nox/deploy/razum
fuser -k 8790/tcp 2>/dev/null; sleep 1
( cd "$RZDIR" && NOX_VRAM_GB=24 NOX_ADVISOR_DEADLINE=240 NOX_SVOD_GRACE=60 NOX_BODY_URL=http://127.0.0.1:8104 nohup "$PY" razum_service.py > /workspace/nox/logs/razum.log 2>&1 & )
sleep 8
A=$(curl -s -m320 -X POST localhost:8790/chat -H 'Content-Type: application/json' -d '{"q":"в чём смысл жизни, кратко но глубоко","source":"owner","depth":3}')
printf '%s' "$A" | $PY -c "import sys,json;d=json.load(sys.stdin);adv=d.get('advisors') or {};print('path    :',d.get('path'));print('ОТВЕТИЛИ :',adv.get('answered'));print('ОТВЕТ   :',(d.get('final') or '')[:280])" 2>/dev/null || { echo '(сырой)'; printf '%s' "$A" | head -c 280; }
echo "AUTOFIT_DONE"
