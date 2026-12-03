#!/bin/bash
# Советник через swap падает (HTTP 500), хотя VRAM свободна и прямой минимальный запуск доходил до загрузки.
# Причина: swap-команда несёт --jinja и --reasoning-budget, а этот билд llama-server (1.1.0-dev) их НЕ принимает (как и --no-mmap).
# Фикс: advisor_serve вырезает ВСЕ неподдерживаемые флаги. Фоновый, результат в logs/council_flags.txt
cd /workspace/nox 2>/dev/null || exit 1
PY=/workspace/nox/venv/bin/python; [ -x "$PY" ] || PY=python3
BIN=/workspace/nox/bin/llama-server; [ -x "$BIN" ] || BIN=$(command -v llama-server)
OUT=/workspace/nox/logs/council_flags.txt; exec >"$OUT" 2>&1
echo "=== FIX FLAGS $(date -u +%FT%TZ) ==="

# карту держим свободной
for s in nox_coder30b nox_rerank nox_brain_gnn nox_brain_gnn_si nox_breath_n2 nox_t91_governor; do supervisorctl stop "$s" >/dev/null 2>&1; done

echo "-- 0) какие флаги реально принимает этот билд --"
"$BIN" --help 2>&1 | grep -iE 'jinja|reasoning|mmap|n-gpu|ctx-size|--host' | head -12

cat > ops/advisor_serve.sh <<WRAP
#!/bin/bash
# Только флаги, которые принимает этот билд: -m --host --port -c. Всё прочее (-fa -ngl --no-mmap --jinja --reasoning-budget) вырезаем.
BIN="$BIN"
args=(); skip=0
for a in "\$@"; do
  case "\$a" in
    -fa|-ngl|--n-gpu-layers|--gpu-layers|--reasoning-budget) skip=1; continue;;
    --no-mmap|--mmap|--jinja) continue;;
  esac
  if [ "\$skip" = 1 ]; then skip=0; continue; fi
  args+=("\$a")
done
exec "\$BIN" "\${args[@]}"
WRAP
chmod +x ops/advisor_serve.sh

echo "-- 1) прямой запуск с ТЕМИ ЖЕ флагами, что шлёт swap, но через advisor_serve (видим, валит ли флаг) --"
M=$(ls -S models/subcores/qwen3-30b-a3b-instruct/*.gguf 2>/dev/null | head -1)
timeout 100 bash ops/advisor_serve.sh --host 127.0.0.1 --port 8137 -m "$M" -c 8192 --parallel 1 -fa on --jinja --reasoning-budget 4096 >/tmp/advflag.log 2>&1 &
sleep 75
if curl -s -m8 http://127.0.0.1:8137/health >/dev/null 2>&1; then echo "   advisor_serve ЗАПУСК: OK ✅"; else echo "   advisor_serve ЗАПУСК: FAIL"; grep -iE 'invalid|error|out of memory|unknown|unrecognized' /tmp/advflag.log | tail -6; fi
fuser -k 8137/tcp 2>/dev/null; sleep 3

echo "-- 2) рестарт swap + warm через swap --"
supervisorctl restart nox_llama_swap >/dev/null 2>&1; sleep 8
R=$(curl -s -m200 -w '\n__HTTP %{http_code}' http://127.0.0.1:8200/v1/chat/completions -H 'Content-Type: application/json' -d '{"model":"adv-qwen3-30b-a3b","messages":[{"role":"user","content":"одно слово: привет"}],"max_tokens":12}' 2>&1)
echo "$R" | tail -c 250

echo ""
echo "-- 3) мозг (слияние=opus) + тест Совета --"
export NOX_BODY_URL=http://127.0.0.1:8104 NOX_VRAM_GB=24 NOX_ADVISOR_DEADLINE=240 NOX_SVOD_GRACE=60 NOX_SVOD_MOA=opus
$PY control_repo/deploy/razum/brain_boot.py >/dev/null 2>&1
RZDIR=/workspace/nox/razum; [ -f "$RZDIR/razum_service.py" ] || RZDIR=/workspace/nox/deploy/razum
fuser -k 8790/tcp 2>/dev/null; sleep 1
( cd "$RZDIR" && NOX_VRAM_GB=24 NOX_ADVISOR_DEADLINE=240 NOX_SVOD_GRACE=60 NOX_SVOD_MOA=opus NOX_BODY_URL=http://127.0.0.1:8104 nohup "$PY" razum_service.py > /workspace/nox/logs/razum.log 2>&1 & )
sleep 8
A=$(curl -s -m340 -X POST localhost:8790/chat -H 'Content-Type: application/json' -d '{"q":"в чём смысл жизни, кратко но глубоко","source":"owner","depth":3}')
printf '%s' "$A" | $PY -c "import sys,json;d=json.load(sys.stdin);adv=d.get('advisors') or {};print('path    :',d.get('path'));print('ОТВЕТИЛИ :',adv.get('answered'));print('ОТВЕТ   :',(d.get('final') or '')[:400])" 2>/dev/null || { echo '(сырой)'; printf '%s' "$A" | head -c 400; }
echo "=== ГОТОВО $(date -u +%FT%TZ) ==="
