#!/bin/bash
# Доводка консилиума В ФОНЕ (переживает обрыв SSH). VRAM уже освобождён (~26ГБ). Поднимает swap+советников, тестит Совет,
# пишет результат в logs/council_result.txt. Запускать: nohup setsid bash deploy/fix_council_finish.sh & , потом cat файла.
cd /workspace/nox 2>/dev/null || exit 1
PY=/workspace/nox/venv/bin/python; [ -x "$PY" ] || PY=python3
BIN=/workspace/nox/bin/llama-server; [ -x "$BIN" ] || BIN=$(command -v llama-server)
OUT=/workspace/nox/logs/council_result.txt
exec >"$OUT" 2>&1
echo "=== ДОВОДКА КОНСИЛИУМА $(date -u +%FT%TZ) ==="

# карту свободной держим: эти службы не нужны для чата (вернём на CPU отдельно)
for s in nox_coder30b nox_rerank nox_brain_gnn nox_brain_gnn_si nox_breath_n2 nox_t91_governor; do supervisorctl stop "$s" >/dev/null 2>&1; done

echo "VRAM:"; nvidia-smi --query-gpu=memory.used,memory.free --format=csv,noheader 2>/dev/null

# advisor_serve: авто-подбор слоёв
cat > ops/advisor_serve.sh <<WRAP
#!/bin/bash
BIN="$BIN"
args=(); skip=0
for a in "\$@"; do
  case "\$a" in -fa) skip=1; continue;; -ngl|--n-gpu-layers|--gpu-layers) skip=1; continue;; --no-mmap|--mmap) continue;; esac
  if [ "\$skip" = 1 ]; then skip=0; continue; fi
  args+=("\$a")
done
exec "\$BIN" "\${args[@]}"
WRAP
chmod +x ops/advisor_serve.sh

# заново вписать советников (конфиг откатывается к 4) + чистка флагов
bash control_repo/deploy/fix_cascade.sh >/dev/null 2>&1
$PY - <<'P'
import yaml,re
SW="/workspace/nox/serve/llama-swap.yaml"; cfg=yaml.safe_load(open(SW)) or {}; m=cfg.get("models",{})
for k,v in m.items():
    if isinstance(v,dict) and "cmd" in v:
        c=v["cmd"]; c=re.sub(r"\s--no-mmap","",c); c=re.sub(r"\s-fa\s+\S+","",c); c=re.sub(r"\s-ngl\s+\d+","",c); v["cmd"]=c
yaml.safe_dump(cfg,open(SW,"w"),allow_unicode=True,sort_keys=False); print("моделей в конфиге:",len(m))
P
supervisorctl start nox_llama_swap >/dev/null 2>&1; supervisorctl restart nox_llama_swap >/dev/null 2>&1; sleep 8
echo "swap отдаёт:"; curl -s -m10 http://127.0.0.1:8200/v1/models | $PY -c "import sys,json;d=json.load(sys.stdin).get('data',[]);print(len(d),', '.join(x['id'] for x in d))" 2>/dev/null

echo "--- прямой прогрев A3B советника (авто-подбор, место есть) ---"
M=$(ls -S models/subcores/qwen3-30b-a3b-instruct/*.gguf 2>/dev/null | head -1)
timeout 120 "$BIN" -m "$M" --host 127.0.0.1 --port 8137 -c 4096 >/tmp/advfin.log 2>&1 &
sleep 75
if curl -s -m8 http://127.0.0.1:8137/health >/dev/null 2>&1; then echo "ПРЯМОЙ ЗАПУСК: OK"; grep -iE 'offloaded|CUDA0 buffer' /tmp/advfin.log | tail -2; else echo "ПРЯМОЙ ЗАПУСК: FAIL"; grep -iE 'out of memory|cudaMalloc|offloaded' /tmp/advfin.log | tail -5; fi
fuser -k 8137/tcp 2>/dev/null; sleep 3

export NOX_BODY_URL=http://127.0.0.1:8104 NOX_VRAM_GB=24 NOX_ADVISOR_DEADLINE=240 NOX_SVOD_GRACE=60
$PY control_repo/deploy/razum/brain_boot.py >/dev/null 2>&1
$PY -c "import json;t=json.load(open('state/nox_topology.json'));a=t.get('advisors') or {};print('советники UP:',[k for k,v in a.items() if v.get('status')=='up'])" 2>/dev/null
RZDIR=/workspace/nox/razum; [ -f "$RZDIR/razum_service.py" ] || RZDIR=/workspace/nox/deploy/razum
fuser -k 8790/tcp 2>/dev/null; sleep 1
( cd "$RZDIR" && NOX_VRAM_GB=24 NOX_ADVISOR_DEADLINE=240 NOX_SVOD_GRACE=60 NOX_BODY_URL=http://127.0.0.1:8104 nohup "$PY" razum_service.py > /workspace/nox/logs/razum.log 2>&1 & )
sleep 8
echo "--- ТЕСТ СОВЕТА depth=3 ---"
A=$(curl -s -m320 -X POST localhost:8790/chat -H 'Content-Type: application/json' -d '{"q":"в чём смысл жизни, кратко но глубоко","source":"owner","depth":3}')
printf '%s' "$A" | $PY -c "import sys,json;d=json.load(sys.stdin);adv=d.get('advisors') or {};print('path    :',d.get('path'));print('ОТВЕТИЛИ :',adv.get('answered'));print('ОТВЕТ   :',(d.get('final') or '')[:400])" 2>/dev/null || { echo '(сырой)'; printf '%s' "$A" | head -c 400; }
echo "=== ГОТОВО $(date -u +%FT%TZ) ==="
