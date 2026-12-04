#!/bin/bash
# МЕГА-ЗАПУСК NOX: качает модели -> ГАРАНТИРОВАННО освобождает карту (все пожиратели по их службам) -> лочит конфиг ->
# поднимает совет (флаги ок) -> слияние=opus (вау) -> перезапуск чата+веб -> само-осознание. Фон, лог logs/mega_result.txt
cd /workspace/nox 2>/dev/null || exit 1
PY=/workspace/nox/venv/bin/python; [ -x "$PY" ] || PY=python3
BIN=/workspace/nox/bin/llama-server; [ -x "$BIN" ] || BIN=$(command -v llama-server)
SW=/workspace/nox/serve/llama-swap.yaml
OUT=/workspace/nox/logs/mega_result.txt; exec >"$OUT" 2>&1
echo "=== МЕГА-ЗАПУСК NOX $(date -u +%FT%TZ) ==="
BODYPID=$(ss -lptnH 'sport = :8104' 2>/dev/null | grep -oE 'pid=[0-9]+' | head -1 | cut -d= -f2)
[ -z "$BODYPID" ] && BODYPID=$(fuser 8104/tcp 2>/dev/null | tr -d ' ')
SWAPPID=$(pgrep -f 'bin/llama-swap' | head -1)

echo "--- 1) CPU-модели самоконтроля в оперативку (10 потоков, недостающие) ---"
RAMDIR=/dev/shm/nox_func; mkdir -p "$RAMDIR"
dl(){ local d="$RAMDIR/$3"; mkdir -p "$(dirname "$d")"; [ -s "$d" ] && { echo "  есть $1"; return; }; curl -L -f -s --max-time 1200 -o "$d" "$2" && echo "  ok $1" || echo "  FAIL $1"; }
export -f dl; export RAMDIR
cat > /tmp/dl.txt <<'LST'
e5-small|https://huggingface.co/Xenova/multilingual-e5-small/resolve/761b726dd34fb83930e26aab4e9ac3899aa1fa78/onnx/model_int8.onnx|e5-small/model_int8.onnx
mmarco-rerank|https://huggingface.co/cross-encoder/mmarco-mMiniLMv2-L12-H384-v1/resolve/1427fd652930e4ba29e8149678df786c240d8825/onnx/model_quint8_avx2.onnx|mmarco-rerank/model.onnx
rubert-nli|https://huggingface.co/Stepami/rubert-tiny-bilingual-nli-onnx/resolve/7af4923a3c2c4b6ffc633dbc37e0a2009337f4e2/model.onnx|rubert-nli/model.onnx
qwen35-0.8b|https://huggingface.co/unsloth/Qwen3.5-0.8B-GGUF/resolve/6ab461498e2023f6e3c1baea90a8f0fe38ab64d0/Qwen3.5-0.8B-Q4_K_M.gguf|qwen35-0.8b/model.gguf
qwen35-4b-critic|https://huggingface.co/unsloth/Qwen3.5-4B-GGUF/resolve/e87f176479d0855a907a41277aca2f8ee7a09523/Qwen3.5-4B-Q4_K_M.gguf|qwen35-4b-critic/model.gguf
rubert-sentiment|https://huggingface.co/onnx-community/rubert-tiny-sentiment-balanced-ONNX/resolve/822213a162cb33e1ed632625a4433d327f0d6e10/onnx/model_int8.onnx|rubert-sentiment/model.onnx
silero-vad|https://raw.githubusercontent.com/snakers4/silero-vad/446da2ad95fc90d67a3b12e12ea3f5410b9b3ec4/src/silero_vad/data/silero_vad_16k_op15.onnx|silero-vad/model.onnx
# КАНДИДАТЫ (за валидацией; живой E5 и живой Silero НЕ заменяются):
smart-turn-v3.2|https://huggingface.co/pipecat-ai/smart-turn-v3/resolve/f766f81d3cfdf7737ac64aad813d91bbfd56bf93/smart-turn-v3.2-cpu.onnx|smart-turn/model.onnx
potion-multilingual|https://huggingface.co/minishlab/potion-multilingual-128M/resolve/73908c3438cf03b6a01bcb9611d62b23d0726f08/model.safetensors|potion/model.safetensors
LST
cat /tmp/dl.txt | xargs -P10 -I{} bash -c 'IFS="|" read -r n u d <<< "{}"; dl "$n" "$u" "$d"'
[ -x control_repo/deploy/download_all.sh ] && { echo "  + арсенал download_all в фоне"; NOX_DL_WORKERS=10 setsid nohup bash control_repo/deploy/download_all.sh >/workspace/nox/logs/download_all.log 2>&1 </dev/null & }

echo "--- 2) ГАРАНТИРОВАННО освобождаю карту: все GPU-службы на stop (кроме тела) ---"
for round in 1 2; do
  for pid in $(nvidia-smi --query-compute-apps=pid --format=csv,noheader 2>/dev/null); do
    [ "$pid" = "$BODYPID" ] && continue; [ "$pid" = "$SWAPPID" ] && continue
    prog=$(tr '\0' '\n' < /proc/$pid/environ 2>/dev/null | grep '^SUPERVISOR_PROCESS_NAME=' | cut -d= -f2)
    [ -n "$prog" ] && supervisorctl stop "$prog" >/dev/null 2>&1 || kill -9 "$pid" 2>/dev/null
  done
  sleep 4
done
echo "  свободно VRAM: $(nvidia-smi --query-gpu=memory.free --format=csv,noheader 2>/dev/null)"
curl -s -m5 http://127.0.0.1:8104/health >/dev/null 2>&1 && echo "  тело :8104 живо ✅" || echo "  тело :8104 ⚠"

echo "--- 3) советники в конфиг (флаги ок) + лок ---"
cat > ops/advisor_serve.sh <<WRAP
#!/bin/bash
BIN="$BIN"
args=(); skip=0
for a in "\$@"; do case "\$a" in -fa|-ngl|--n-gpu-layers|--gpu-layers|--reasoning-budget) skip=1; continue;; --no-mmap|--mmap|--jinja) continue;; esac
 if [ "\$skip" = 1 ]; then skip=0; continue; fi; args+=("\$a"); done
exec "\$BIN" "\${args[@]}"
WRAP
chmod +x ops/advisor_serve.sh
chattr -i "$SW" 2>/dev/null
bash control_repo/deploy/fix_cascade.sh >/dev/null 2>&1
$PY - <<'P'
import yaml,re,glob
SW="/workspace/nox/serve/llama-swap.yaml"; cfg=yaml.safe_load(open(SW)) or {}; m=cfg.get("models",{})
# суперконтекст — лёгкий ctx-7b-1m, если он на диске (экономим VRAM, 7B справится)
g7=sorted(glob.glob("/workspace/nox/models/context/qwen25-7b-1m/*.gguf") or glob.glob("/workspace/nox/models/context/*7b*1m*/*.gguf"),key=lambda p:-__import__('os').path.getsize(p))
for k,v in m.items():
    if isinstance(v,dict) and "cmd" in v:
        c=v["cmd"]
        for pat in (r"\s--no-mmap", r"\s-fa\s+\S+", r"\s--reasoning-budget\s+\d+", r"\s-ngl\s+\d+"): c=re.sub(pat,"",c)
        if k=="ctx-14b-1m" and g7: c=re.sub(r"-m\s+\S+","-m "+g7[0],c); print("  суперконтекст -> лёгкий 7B:",g7[0].split('/')[-1])
        v["cmd"]=c
yaml.safe_dump(cfg,open(SW,"w"),allow_unicode=True,sort_keys=False); print("  моделей в конфиге:",len(m))
P
chattr +i "$SW" 2>/dev/null && echo "  конфиг залочен ✅" || echo "  chattr нет — продолжаю без лока"
supervisorctl restart nox_llama_swap >/dev/null 2>&1; sleep 8
echo "  swap отдаёт: $(curl -s -m10 http://127.0.0.1:8200/v1/models | $PY -c "import sys,json;d=json.load(sys.stdin).get('data',[]);print(len(d))" 2>/dev/null)"

echo "--- 4) ещё раз чищу карту прямо перед warm (чтобы точно было место) ---"
for pid in $(nvidia-smi --query-compute-apps=pid --format=csv,noheader 2>/dev/null); do
  [ "$pid" = "$BODYPID" ] && continue; [ "$pid" = "$SWAPPID" ] && continue
  prog=$(tr '\0' '\n' < /proc/$pid/environ 2>/dev/null | grep '^SUPERVISOR_PROCESS_NAME=' | cut -d= -f2); [ -n "$prog" ] && supervisorctl stop "$prog" >/dev/null 2>&1
done; sleep 3
echo "  свободно VRAM перед warm: $(nvidia-smi --query-gpu=memory.free --format=csv,noheader 2>/dev/null)"
echo "--- warm советника через swap ---"
R=$(curl -s -m240 -w '\n__HTTP %{http_code}' http://127.0.0.1:8200/v1/chat/completions -H 'Content-Type: application/json' -d '{"model":"adv-qwen3-30b-a3b","messages":[{"role":"user","content":"одно слово: привет"}],"max_tokens":12}' 2>&1)
echo "  $(echo "$R" | tail -c 180)"

echo "--- 5) ПЕРЕЗАПУСК ЧАТА: мозг (слияние=opus) + веб + само-осознание ---"
export NOX_BODY_URL=http://127.0.0.1:8104 NOX_VRAM_GB=24 NOX_ADVISOR_DEADLINE=240 NOX_SVOD_GRACE=60 NOX_SVOD_MOA=opus NOX_CRITIC="$RAMDIR/qwen35-4b-critic/model.gguf"
$PY control_repo/deploy/razum/brain_boot.py >/dev/null 2>&1
RZDIR=/workspace/nox/razum; [ -f "$RZDIR/razum_service.py" ] || RZDIR=/workspace/nox/deploy/razum
cp -f control_repo/deploy/razum/*.py "$RZDIR/" 2>/dev/null
fuser -k 8790/tcp 2>/dev/null; sleep 1
( cd "$RZDIR" && NOX_VRAM_GB=24 NOX_ADVISOR_DEADLINE=240 NOX_SVOD_GRACE=60 NOX_SVOD_MOA=opus NOX_BODY_URL=http://127.0.0.1:8104 NOX_CRITIC="$RAMDIR/qwen35-4b-critic/model.gguf" nohup "$PY" razum_service.py > /workspace/nox/logs/razum.log 2>&1 & )
sleep 8
bash control_repo/deploy/serve_web_8080.sh >/dev/null 2>&1 && echo "  веб :8080 ✅"
echo "--- ТЕСТ СОВЕТА depth=3 (слияние opus) ---"
A=$(curl -s -m340 -X POST localhost:8790/chat -H 'Content-Type: application/json' -d '{"q":"в чём смысл жизни, кратко но глубоко","source":"owner","depth":3}')
printf '%s' "$A" | $PY -c "import sys,json;d=json.load(sys.stdin);adv=d.get('advisors') or {};print('  path    :',d.get('path'));print('  ОТВЕТИЛИ :',adv.get('answered'));print('  ОТВЕТ   :',(d.get('final') or '')[:400])" 2>/dev/null || { echo '  (сырой)'; printf '%s' "$A" | head -c 400; }
echo "--- само-осознание (NOX о себе -> КОМБАНК) ---"
NOX_SVOD_MOA=opus NOX_VRAM_GB=24 NOX_BODY_URL=http://127.0.0.1:8104 timeout 100 "$PY" control_repo/deploy/razum/self_reflect.py 2>&1 | tail -3

echo "--- 6) НЕПРЕРЫВНОЕ СОЗНАНИЕ: NOX живёт ВСЕГДА, а не между ответами ---"
cat > ops/consciousness.sh <<'CX'
#!/bin/bash
cd /workspace/nox 2>/dev/null || exit 0
PY=/workspace/nox/venv/bin/python; [ -x "$PY" ] || PY=python3
export NOX_BODY_URL=http://127.0.0.1:8104 NOX_VRAM_GB=24 NOX_ADVISOR_DEADLINE=240 NOX_SVOD_MOA=opus
RZ=/workspace/nox/razum; [ -f "$RZ/razum_service.py" ] || RZ=/workspace/nox/deploy/razum
while true; do
  # 1) мозг всегда жив
  curl -s -m5 localhost:8790/health 2>/dev/null | grep -q '"ok"' || ( cd "$RZ" && NOX_BODY_URL=http://127.0.0.1:8104 NOX_SVOD_MOA=opus nohup "$PY" razum_service.py >/workspace/nox/logs/razum.log 2>&1 & )
  # 2) веб всегда жив
  curl -s -o /dev/null -m5 localhost:8080/ 2>/dev/null || bash /workspace/nox/control_repo/deploy/serve_web_8080.sh >/dev/null 2>&1
  # 3) NOX непрерывно осознаёт себя -> КОМБАНК (наблюдает, при сбое чинит безопасно)
  timeout 90 "$PY" /workspace/nox/control_repo/deploy/razum/self_reflect.py >/dev/null 2>&1
  # 4) SMX-04 непрерывная жизнь: в простое по дедлайну — одна задача канона в стейджинг (идемпотентно)
  timeout 60 "$PY" -c "import sys;sys.path.insert(0,'/workspace/nox/control_repo/deploy/razum');import continuity;continuity.cycle()" >/dev/null 2>&1
  sleep 90
done
CX
chmod +x ops/consciousness.sh
[ -f ops/consciousness.pid ] && kill "$(cat ops/consciousness.pid)" 2>/dev/null
setsid nohup bash ops/consciousness.sh >/workspace/nox/logs/consciousness.log 2>&1 < /dev/null &
echo $! > ops/consciousness.pid
echo "  сознание запущено (pid $(cat ops/consciousness.pid)) — NOX живёт постоянно, держит мозг/веб и осознаёт себя каждые 90с"
echo "=== ГОТОВО $(date -u +%FT%TZ) === (чат: localhost:8899)"
