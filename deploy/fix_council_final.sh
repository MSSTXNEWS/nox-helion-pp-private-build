#!/bin/bash
# ФИНАЛЬНЫЙ фикс консилиума: советники падали при загрузке (status=500) — флаг -fa on на Turing RTX 8000 + OOM от 5 крупных разом.
# 1) Turing-safe advisor_serve.sh (убирает -fa, полный оффлоад). 2) реалистичный VRAM-бюджет -> грузим по одному. 3) тест.
cd /workspace/nox 2>/dev/null || exit 1
PY=/workspace/nox/venv/bin/python; [ -x "$PY" ] || PY=python3
mkdir -p ops logs

echo "== 1) пишу Turing-safe ops/advisor_serve.sh (sanitize -fa, -ngl 999) =="
[ -f ops/advisor_serve.sh ] && cp -f ops/advisor_serve.sh ops/advisor_serve.sh.bak_$(date +%s)
BIN=/workspace/nox/bin/llama-server; [ -x "$BIN" ] || BIN=$(command -v llama-server)
cat > ops/advisor_serve.sh <<WRAP
#!/bin/bash
# Запуск одного советника под llama-swap. Turing-safe: вырезаем -fa (flash-attn крашит на RTX 8000), полный оффлоад, без mmap.
BIN="$BIN"
args=(); skip=0
for a in "\$@"; do
  if [ "\$a" = "-fa" ]; then skip=1; continue; fi
  if [ "\$skip" = 1 ]; then skip=0; continue; fi
  args+=("\$a")
done
exec "\$BIN" "\${args[@]}" -ngl 999 --no-mmap
WRAP
chmod +x ops/advisor_serve.sh
echo "  BIN=$BIN"
echo "  advisor_serve.sh готов"

echo "== 2) в yaml снижаю контекст советников -c -> 8192 (режем KV/OOM) =="
$PY - <<'P'
import yaml,glob,re,os
SW="/workspace/nox/serve/llama-swap.yaml"
cfg=yaml.safe_load(open(SW)) or {}; m=cfg.get("models",{}); n=0
for k,v in m.items():
    if isinstance(v,dict) and "cmd" in v and (k.startswith("adv-") or k.startswith("ctx-")):
        c=v["cmd"]
        c=re.sub(r"-c\s+\d+","-c 8192",c)
        c=c.replace("-fa on","").replace("-fa off","").replace("  "," ")
        v["cmd"]=c; n+=1
yaml.safe_dump(cfg,open(SW,"w"),allow_unicode=True,sort_keys=False)
print("  поправлено советников:",n)
P

echo "== 3) рестарт llama-swap =="
supervisorctl stop nox_llama_swap 2>/dev/null; pkill -9 -f 'bin/llama-swap' 2>/dev/null; sleep 5
supervisorctl start nox_llama_swap 2>/dev/null; sleep 8

echo "== 4) ПРЯМОЙ тест: грузим ОДНОГО советника adv-qwen3-30b-a3b (A3B, лёгкий) =="
R=$(curl -s -m180 -w '\n__HTTP %{http_code} %{time_total}s' http://127.0.0.1:8200/v1/chat/completions -H 'Content-Type: application/json' -d '{"model":"adv-qwen3-30b-a3b","messages":[{"role":"user","content":"ответь одним словом: привет"}],"max_tokens":16}' 2>&1)
echo "$R" | tail -c 500
echo ""
echo "   -> если тут 200 и слово — советники грузятся. Если 500 — смотрю stderr модели:"
echo "$R" | grep -q '__HTTP 200' || { supervisorctl tail -4000 nox_llama_swap stdout 2>/dev/null | grep -iE 'error|cuda|out of memory|assert|abort|failed|illegal' | tail -12; }

echo "== 5) реалистичный VRAM-бюджет (тело ~22ГБ на карте -> советнику ~24ГБ) -> грузим по одному =="
export NOX_BODY_URL=http://127.0.0.1:8104 NOX_VRAM_GB=24 NOX_ADVISOR_DEADLINE=200 NOX_SVOD_GRACE=40
$PY control_repo/deploy/razum/brain_boot.py >/dev/null 2>&1
RZDIR=/workspace/nox/razum; [ -f "$RZDIR/razum_service.py" ] || RZDIR=/workspace/nox/deploy/razum
fuser -k 8790/tcp 2>/dev/null; sleep 1
( cd "$RZDIR" && NOX_VRAM_GB=24 NOX_ADVISOR_DEADLINE=200 NOX_SVOD_GRACE=40 NOX_BODY_URL=http://127.0.0.1:8104 nohup "$PY" razum_service.py > /workspace/nox/logs/razum.log 2>&1 & )
sleep 8

echo "== 6) ТЕСТ СОВЕТА (depth=3) — кто ответил =="
A=$(curl -s -m300 -X POST localhost:8790/chat -H 'Content-Type: application/json' -d '{"q":"в чём смысл жизни, кратко но глубоко","source":"owner","depth":3}')
printf '%s' "$A" | $PY -c "import sys,json;d=json.load(sys.stdin);adv=d.get('advisors') or {};print('path    :',d.get('path'));print('ОТВЕТИЛИ :',adv.get('answered'));print('ОТВЕТ   :',(d.get('final') or '')[:300])" 2>/dev/null || { echo '(сырой)'; printf '%s' "$A" | head -c 300; }
echo "COUNCIL_FINAL_DONE"
