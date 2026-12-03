#!/bin/bash
# Причина краха советников: (1) этот билд llama-server (1.1.0-dev) НЕ принимает --no-mmap -> процесс падает мгновенно.
# (2) VRAM забит (тело+студии+мелкие) -> крупный советник не влезает. Фикс: чистый advisor_serve (без --no-mmap/-fa),
# заново вписать советников, освободить VRAM (выгрузить студии-GPU временно) и протестить через swap.
cd /workspace/nox 2>/dev/null || exit 1
PY=/workspace/nox/venv/bin/python; [ -x "$PY" ] || PY=python3
BIN=/workspace/nox/bin/llama-server; [ -x "$BIN" ] || BIN=$(command -v llama-server)

echo "== 1) чистый advisor_serve.sh (вырезаем --no-mmap и -fa — этот билд их не берёт) =="
cp -f ops/advisor_serve.sh ops/advisor_serve.sh.bak_$(date +%s) 2>/dev/null
cat > ops/advisor_serve.sh <<WRAP
#!/bin/bash
BIN="$BIN"
args=(); skip=0
for a in "\$@"; do
  case "\$a" in
    -fa) skip=1; continue;;
    --no-mmap|--mmap) continue;;
  esac
  if [ "\$skip" = 1 ]; then skip=0; continue; fi
  args+=("\$a")
done
exec "\$BIN" "\${args[@]}" -ngl 999
WRAP
chmod +x ops/advisor_serve.sh

echo "== 2) заново вписываю крупных советников в конфиг (он откатился к 4) =="
bash control_repo/deploy/fix_cascade.sh >/dev/null 2>&1
# на всякий: вычистить --no-mmap/-fa из cmd в yaml
$PY - <<'P'
import yaml,re
SW="/workspace/nox/serve/llama-swap.yaml"
cfg=yaml.safe_load(open(SW)) or {}; m=cfg.get("models",{})
for k,v in m.items():
    if isinstance(v,dict) and "cmd" in v:
        v["cmd"]=re.sub(r"\s--no-mmap","",re.sub(r"\s-fa\s+\S+","",v["cmd"]))
yaml.safe_dump(cfg,open(SW,"w"),allow_unicode=True,sort_keys=False)
print("моделей в конфиге:",len(m))
P

echo "== 3) освобождаю VRAM: временно выгружаю студии-GPU (flux/gigaam/whisper), чтобы советник влез =="
supervisorctl stop nox_studii 2>/dev/null; pkill -9 -f 'flux\|comfyui\|gigaam\|whisper\|studii_serve' 2>/dev/null; sleep 4
supervisorctl restart nox_llama_swap 2>/dev/null; sleep 6
echo "VRAM после очистки:"; nvidia-smi --query-gpu=memory.used,memory.free --format=csv,noheader 2>/dev/null

echo "== 4) прямой запуск A3B советника с ПРАВИЛЬНЫМИ флагами (без --no-mmap) =="
M=$(ls -S models/subcores/qwen3-30b-a3b-instruct/*.gguf 2>/dev/null | head -1)
timeout 60 "$BIN" -m "$M" --host 127.0.0.1 --port 8137 -c 4096 -ngl 999 >/tmp/adv_test.log 2>&1 &
TPID=$!; sleep 45
if curl -s -m8 http://127.0.0.1:8137/health >/dev/null 2>&1; then echo "ПРЯМОЙ ЗАПУСК: ✅ сервер поднялся (флаги ок, VRAM хватило)"; else echo "ПРЯМОЙ ЗАПУСК: ❌"; tail -15 /tmp/adv_test.log; fi
kill $TPID 2>/dev/null; fuser -k 8137/tcp 2>/dev/null; sleep 3

echo "== 5) через swap: прогрев adv-qwen3-30b-a3b (swap сам свопает) =="
R=$(curl -s -m200 -w '\n__HTTP %{http_code}' http://127.0.0.1:8200/v1/chat/completions -H 'Content-Type: application/json' -d '{"model":"adv-qwen3-30b-a3b","messages":[{"role":"user","content":"одно слово: привет"}],"max_tokens":12}' 2>&1)
echo "$R" | tail -c 300

echo ""
echo "== 6) топология + мозг (VRAM=24) + тест Совета =="
export NOX_BODY_URL=http://127.0.0.1:8104 NOX_VRAM_GB=24 NOX_ADVISOR_DEADLINE=220 NOX_SVOD_GRACE=50
$PY control_repo/deploy/razum/brain_boot.py >/dev/null 2>&1
$PY -c "import json;t=json.load(open('state/nox_topology.json'));a=t.get('advisors') or {};print('советники UP:',[k for k,v in a.items() if v.get('status')=='up'])" 2>/dev/null
RZDIR=/workspace/nox/razum; [ -f "$RZDIR/razum_service.py" ] || RZDIR=/workspace/nox/deploy/razum
fuser -k 8790/tcp 2>/dev/null; sleep 1
( cd "$RZDIR" && NOX_VRAM_GB=24 NOX_ADVISOR_DEADLINE=220 NOX_SVOD_GRACE=50 NOX_BODY_URL=http://127.0.0.1:8104 nohup "$PY" razum_service.py > /workspace/nox/logs/razum.log 2>&1 & )
sleep 8
A=$(curl -s -m300 -X POST localhost:8790/chat -H 'Content-Type: application/json' -d '{"q":"в чём смысл жизни, кратко но глубоко","source":"owner","depth":3}')
printf '%s' "$A" | $PY -c "import sys,json;d=json.load(sys.stdin);adv=d.get('advisors') or {};print('path    :',d.get('path'));print('ОТВЕТИЛИ :',adv.get('answered'));print('ОТВЕТ   :',(d.get('final') or '')[:280])" 2>/dev/null || { echo '(сырой)'; printf '%s' "$A" | head -c 280; }
echo "(студии подниму обратно после подтверждения совета)"
echo "FIX_V2_DONE"
