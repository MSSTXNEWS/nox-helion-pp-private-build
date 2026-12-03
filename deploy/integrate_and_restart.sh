#!/bin/bash
# ЕДИНЫЙ интегратор (фоновый, переживает обрыв SSH). 1) качает недостающие CPU-модели в оперативку (tmpfs). 2) слияние ответов -> opus (вау).
# 3) советники авто-подбор слоёв, swap. 4) перезапуск чата (razum+веб). 5) тест Совета. Результат: logs/integrate_result.txt
cd /workspace/nox 2>/dev/null || exit 1
PY=/workspace/nox/venv/bin/python; [ -x "$PY" ] || PY=python3
BIN=/workspace/nox/bin/llama-server; [ -x "$BIN" ] || BIN=$(command -v llama-server)
OUT=/workspace/nox/logs/integrate_result.txt
exec >"$OUT" 2>&1
echo "=== ИНТЕГРАЦИЯ + ПЕРЕЗАПУСК ЧАТА $(date -u +%FT%TZ) ==="

RAMDIR=/dev/shm/nox_func; mkdir -p "$RAMDIR"
echo "--- 1) CPU-модели в оперативку ($RAMDIR), 10 потоков параллельно, только недостающие ---"
dl(){ # name url dest — запускается в фоне
  local d="$RAMDIR/$3"; mkdir -p "$(dirname "$d")"
  if [ -s "$d" ]; then echo "  есть: $1"; return; fi
  if curl -L -f -s --max-time 1200 -o "$d" "$2"; then echo "  ok $1 $(du -h "$d" 2>/dev/null|cut -f1)"; else echo "  FAIL $1"; fi
}
export -f dl; export RAMDIR
cat > /tmp/dl_list.txt <<'LST'
e5-small|https://huggingface.co/Xenova/multilingual-e5-small/resolve/761b726dd34fb83930e26aab4e9ac3899aa1fa78/onnx/model_int8.onnx|e5-small/model_int8.onnx
mmarco-rerank|https://huggingface.co/cross-encoder/mmarco-mMiniLMv2-L12-H384-v1/resolve/1427fd652930e4ba29e8149678df786c240d8825/onnx/model_quint8_avx2.onnx|mmarco-rerank/model.onnx
rubert-nli|https://huggingface.co/Stepami/rubert-tiny-bilingual-nli-onnx/resolve/7af4923a3c2c4b6ffc633dbc37e0a2009337f4e2/model.onnx|rubert-nli/model.onnx
qwen35-0.8b|https://huggingface.co/unsloth/Qwen3.5-0.8B-GGUF/resolve/6ab461498e2023f6e3c1baea90a8f0fe38ab64d0/Qwen3.5-0.8B-Q4_K_M.gguf|qwen35-0.8b/model.gguf
qwen35-4b-critic|https://huggingface.co/unsloth/Qwen3.5-4B-GGUF/resolve/e87f176479d0855a907a41277aca2f8ee7a09523/Qwen3.5-4B-Q4_K_M.gguf|qwen35-4b-critic/model.gguf
rubert-sentiment|https://huggingface.co/onnx-community/rubert-tiny-sentiment-balanced-ONNX/resolve/822213a162cb33e1ed632625a4433d327f0d6e10/onnx/model_int8.onnx|rubert-sentiment/model.onnx
silero-vad|https://raw.githubusercontent.com/snakers4/silero-vad/446da2ad95fc90d67a3b12e12ea3f5410b9b3ec4/src/silero_vad/data/silero_vad_16k_op15.onnx|silero-vad/model.onnx
LST
cat /tmp/dl_list.txt | xargs -P10 -I{} bash -c 'IFS="|" read -r n u d <<< "{}"; dl "$n" "$u" "$d"'
# полный арсенал (82 модели, недостающие) — отдельным 10-поточным загрузчиком в фоне (RAM+диск, что влезет)
[ -x control_repo/deploy/download_all.sh ] && { echo "  + запускаю полный арсенал download_all.sh в фоне (10 потоков)"; NOX_DL_WORKERS=10 setsid nohup bash control_repo/deploy/download_all.sh >/workspace/nox/logs/download_all.log 2>&1 </dev/null & }
# реестр для мозга: что добавлено на CPU
$PY - <<P
import json,glob,os
R="$RAMDIR"; reg={}
for d in sorted(glob.glob(R+"/*/")):
    f=sorted(glob.glob(d+"*"),key=lambda p:-os.path.getsize(p)) if os.path.isdir(d) else []
    if f: reg[os.path.basename(d.rstrip("/"))]={"path":f[0],"bytes":os.path.getsize(f[0]),"device":"cpu"}
json.dump(reg,open("/workspace/nox/state/cpu_models.json","w"),ensure_ascii=False,indent=1)
print("  в реестре CPU-моделей:",len(reg))
P

echo "--- 2) держу карту свободной (пожиратели на stop) ---"
for s in nox_coder30b nox_rerank nox_brain_gnn nox_brain_gnn_si nox_breath_n2 nox_t91_governor; do supervisorctl stop "$s" >/dev/null 2>&1; done
nvidia-smi --query-gpu=memory.free --format=csv,noheader 2>/dev/null | sed 's/^/  свободно VRAM: /'

echo "--- 3) советники: авто-подбор слоёв + заново в конфиг ---"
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
bash control_repo/deploy/fix_cascade.sh >/dev/null 2>&1
$PY - <<'P'
import yaml,re
SW="/workspace/nox/serve/llama-swap.yaml"; cfg=yaml.safe_load(open(SW)) or {}; m=cfg.get("models",{})
for k,v in m.items():
    if isinstance(v,dict) and "cmd" in v:
        c=v["cmd"]; c=re.sub(r"\s--no-mmap","",c); c=re.sub(r"\s-fa\s+\S+","",c); c=re.sub(r"\s-ngl\s+\d+","",c); v["cmd"]=c
yaml.safe_dump(cfg,open(SW,"w"),allow_unicode=True,sort_keys=False); print("  моделей в конфиге:",len(m))
P
supervisorctl restart nox_llama_swap >/dev/null 2>&1; sleep 8

echo "--- 4) ПЕРЕЗАПУСК ЧАТА: мозг (слияние=opus для вау) + веб ---"
export NOX_BODY_URL=http://127.0.0.1:8104 NOX_VRAM_GB=24 NOX_ADVISOR_DEADLINE=240 NOX_SVOD_GRACE=60 NOX_SVOD_MOA=opus NOX_CPU_MODELS=/workspace/nox/state/cpu_models.json
$PY control_repo/deploy/razum/brain_boot.py >/dev/null 2>&1
$PY -c "import json;t=json.load(open('state/nox_topology.json'));a=t.get('advisors') or {};print('  советники UP:',[k for k,v in a.items() if v.get('status')=='up'])" 2>/dev/null
RZDIR=/workspace/nox/razum; [ -f "$RZDIR/razum_service.py" ] || RZDIR=/workspace/nox/deploy/razum
fuser -k 8790/tcp 2>/dev/null; sleep 1
( cd "$RZDIR" && NOX_VRAM_GB=24 NOX_ADVISOR_DEADLINE=240 NOX_SVOD_GRACE=60 NOX_SVOD_MOA=opus NOX_BODY_URL=http://127.0.0.1:8104 NOX_CPU_MODELS=/workspace/nox/state/cpu_models.json nohup "$PY" razum_service.py > /workspace/nox/logs/razum.log 2>&1 & )
sleep 8
bash control_repo/deploy/serve_web_8080.sh >/dev/null 2>&1 && echo "  веб :8080 перезапущен"

echo "--- 5) ТЕСТ СОВЕТА depth=3 (слияние opus) ---"
A=$(curl -s -m340 -X POST localhost:8790/chat -H 'Content-Type: application/json' -d '{"q":"в чём смысл жизни, кратко но глубоко","source":"owner","depth":3}')
printf '%s' "$A" | $PY -c "import sys,json;d=json.load(sys.stdin);adv=d.get('advisors') or {};print('path    :',d.get('path'));print('ОТВЕТИЛИ :',adv.get('answered'));print('ОТВЕТ   :',(d.get('final') or '')[:400])" 2>/dev/null || { echo '(сырой)'; printf '%s' "$A" | head -c 400; }

echo "--- 6) САМО-ОСОЗНАНИЕ: NOX смотрит на себя (критик Qwen3.5-4B + суперконтекст) и пишет в КОМБАНК ---"
export NOX_CRITIC="$RAMDIR/qwen35-4b-critic/model.gguf"
NOX_SVOD_MOA=opus NOX_VRAM_GB=24 NOX_BODY_URL=http://127.0.0.1:8104 NOX_CRITIC="$RAMDIR/qwen35-4b-critic/model.gguf" timeout 120 "$PY" control_repo/deploy/razum/self_reflect.py 2>&1 | tail -5
echo "  КОМБАНК: state/kombank.json (владелец видит рассуждение NOX о себе)"
echo "=== ГОТОВО $(date -u +%FT%TZ) === (чат: localhost:8899 через туннель)"
