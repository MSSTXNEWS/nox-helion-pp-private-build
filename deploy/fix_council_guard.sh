#!/bin/bash
# "Убей лишние службы, держи карту правильно". Советники уступают друг другу (swap), один 18ГБ влезает рядом с телом —
# мешают только ~10ГБ лишних служб (микроядра/студии), которые респавнятся. Создаём GPU-СТРАЖ: постоянно держит на карте
# ТОЛЬКО тело + swap + советников совета, всё лишнее глушит. Тогда совет всегда влезает. Фон, лог council_guard.txt
cd /workspace/nox 2>/dev/null || exit 1
PY=/workspace/nox/venv/bin/python; [ -x "$PY" ] || PY=python3
BIN=/workspace/nox/bin/llama-server; [ -x "$BIN" ] || BIN=$(command -v llama-server)
OUT=/workspace/nox/logs/council_guard.txt; exec >"$OUT" 2>&1
echo "=== GPU-СТРАЖ + СОВЕТ $(date -u +%FT%TZ) ==="

# --- GPU-страж: держать на карте только тело, swap и модели совета ---
cat > ops/gpu_guard.sh <<'GUARD'
#!/bin/bash
# Оставляет на видеокарте ТОЛЬКО: тело(:8104), llama-swap и загруженную советником модель (big/council, subcores, warm, agents, context).
# Всё остальное (микроядра/студии на GPU) — глушит по его службе supervisor (не вернётся) или kill (orphan). Каждые 12с.
while true; do
  BODYPID=$(ss -lptnH 'sport = :8104' 2>/dev/null | grep -oE 'pid=[0-9]+' | head -1 | cut -d= -f2); [ -z "$BODYPID" ] && BODYPID=$(fuser 8104/tcp 2>/dev/null | tr -d ' ')
  SWAPPID=$(pgrep -f 'bin/llama-swap' | head -1)
  for pid in $(nvidia-smi --query-compute-apps=pid --format=csv,noheader 2>/dev/null); do
    [ "$pid" = "$BODYPID" ] && continue
    [ "$pid" = "$SWAPPID" ] && continue
    cmd=$(tr '\0' ' ' < /proc/$pid/cmdline 2>/dev/null)
    # советник, загруженный swap — НЕ трогать
    echo "$cmd" | grep -qE 'big/council|subcores/qwen3-30b|warm/qwq|warm/qwen3|agents/qwen3coder|context/qwen25|advisor_serve' && continue
    prog=$(tr '\0' '\n' < /proc/$pid/environ 2>/dev/null | grep '^SUPERVISOR_PROCESS_NAME=' | cut -d= -f2)
    [ -n "$prog" ] && supervisorctl stop "$prog" >/dev/null 2>&1 || kill -9 "$pid" 2>/dev/null
  done
  sleep 12
done
GUARD
chmod +x ops/gpu_guard.sh
[ -f ops/gpu_guard.pid ] && kill "$(cat ops/gpu_guard.pid)" 2>/dev/null
setsid nohup bash ops/gpu_guard.sh >/workspace/nox/logs/gpu_guard.log 2>&1 < /dev/null &
echo $! > ops/gpu_guard.pid
echo "  GPU-страж запущен (pid $(cat ops/gpu_guard.pid)) — карта чистая 24/7"
sleep 18   # дать стражу очистить карту
echo "  свободно VRAM: $(nvidia-smi --query-gpu=memory.free --format=csv,noheader 2>/dev/null)"

# --- конфиг советников (флаги ок) ---
cat > ops/advisor_serve.sh <<WRAP
#!/bin/bash
BIN="$BIN"
args=(); skip=0
for a in "\$@"; do case "\$a" in -fa|-ngl|--n-gpu-layers|--gpu-layers|--reasoning-budget) skip=1; continue;; --no-mmap|--mmap|--jinja) continue;; esac
 if [ "\$skip" = 1 ]; then skip=0; continue; fi; args+=("\$a"); done
exec "\$BIN" "\${args[@]}"
WRAP
chmod +x ops/advisor_serve.sh
bash control_repo/deploy/fix_cascade.sh >/dev/null 2>&1
$PY - <<'P'
import yaml,re
SW="/workspace/nox/serve/llama-swap.yaml"; cfg=yaml.safe_load(open(SW)) or {}; m=cfg.get("models",{})
for k,v in m.items():
    if isinstance(v,dict) and "cmd" in v:
        c=v["cmd"]
        for pat in (r"\s--no-mmap", r"\s-fa\s+\S+", r"\s--reasoning-budget\s+\d+", r"\s-ngl\s+\d+"): c=re.sub(pat,"",c)
        v["cmd"]=c
yaml.safe_dump(cfg,open(SW,"w"),allow_unicode=True,sort_keys=False); print("  моделей:",len(m))
P
supervisorctl restart nox_llama_swap >/dev/null 2>&1; sleep 7
echo "  свободно перед warm (страж держит): $(nvidia-smi --query-gpu=memory.free --format=csv,noheader 2>/dev/null)"
echo "-- warm советника через swap --"
R=$(curl -s -m260 -w '\n__HTTP %{http_code}' http://127.0.0.1:8200/v1/chat/completions -H 'Content-Type: application/json' -d '{"model":"adv-qwen3-30b-a3b","messages":[{"role":"user","content":"одно слово: привет"}],"max_tokens":12}' 2>&1)
echo "  warm: $(echo "$R" | tail -c 160)"

echo "-- мозг (слияние=opus) + ТЕСТ СОВЕТА --"
export NOX_BODY_URL=http://127.0.0.1:8104 NOX_VRAM_GB=24 NOX_ADVISOR_DEADLINE=240 NOX_SVOD_GRACE=60 NOX_SVOD_MOA=opus
$PY control_repo/deploy/razum/brain_boot.py >/dev/null 2>&1
RZDIR=/workspace/nox/razum; [ -f "$RZDIR/razum_service.py" ] || RZDIR=/workspace/nox/deploy/razum
cp -f control_repo/deploy/razum/*.py "$RZDIR/" 2>/dev/null
fuser -k 8790/tcp 2>/dev/null; sleep 1
( cd "$RZDIR" && NOX_VRAM_GB=24 NOX_ADVISOR_DEADLINE=240 NOX_SVOD_GRACE=60 NOX_SVOD_MOA=opus NOX_BODY_URL=http://127.0.0.1:8104 nohup "$PY" razum_service.py > /workspace/nox/logs/razum.log 2>&1 & )
sleep 8
A=$(curl -s -m340 -X POST localhost:8790/chat -H 'Content-Type: application/json' -d '{"q":"в чём смысл жизни, кратко но глубоко","source":"owner","depth":3}')
printf '%s' "$A" | $PY -c "import sys,json;d=json.load(sys.stdin);adv=d.get('advisors') or {};print('  path    :',d.get('path'));print('  ОТВЕТИЛИ :',adv.get('answered'));print('  ОТВЕТ   :',(d.get('final') or '')[:400])" 2>/dev/null || { echo '  (сырой)'; printf '%s' "$A" | head -c 400; }
echo "=== ГОТОВО $(date -u +%FT%TZ) === (страж держит карту 24/7)"
