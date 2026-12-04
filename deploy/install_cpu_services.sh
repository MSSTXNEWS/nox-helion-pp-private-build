#!/bin/bash
# CPU-службы функциональных моделей (карта остаётся телу+совету). CUDA_VISIBLE_DEVICES="" везде. Порты 8120-8135. Ничего не удаляется.
R=/workspace/nox; D=$(cd "$(dirname "$0")" && pwd); OPS=$R/ops/cpu_serve; M=/dev/shm/nox_func; mkdir -p "$OPS" $R/agent/out
cp "$D"/cpu_serve/*.py "$OPS"/
CONF=$(dirname "$(grep -rl 'nox_llama_swap' /etc/supervisor* 2>/dev/null | grep -E '\.conf$' | head -1)")
[ -d "$CONF" ] || CONF=/etc/supervisor/conf.d
BIN=$R/bin/llama-server; [ -x "$BIN" ] || BIN=$(command -v llama-server)
PIP="$R/venv/bin/python -m pip install --break-system-packages -q onnxruntime numpy tokenizers"
onnx(){ # имя порт роль модель
cat > "$CONF/nox_cpu_$1.conf" <<CFG
[program:nox_cpu_$1]
command=/bin/bash -lc '$R/venv/bin/python -c "import onnxruntime" 2>/dev/null || $PIP; CUDA_VISIBLE_DEVICES="" exec $R/venv/bin/python $OPS/onnx_role.py --role $3 --model $M/$4 --port $2 --threads 2'
environment=CUDA_VISIBLE_DEVICES=""
directory=$R
autostart=true
autorestart=true
stdout_logfile=$R/agent/out/nox_cpu_$1.log
stderr_logfile=$R/agent/out/nox_cpu_$1.err
CFG
}
gguf(){ # имя порт модель потоки ctx
cat > "$CONF/nox_cpu_$1.conf" <<CFG
[program:nox_cpu_$1]
command=/bin/bash -lc 'CUDA_VISIBLE_DEVICES="" exec $BIN -m $M/$3 --host 127.0.0.1 --port $2 -ngl 0 -t $4 -c $5'
environment=CUDA_VISIBLE_DEVICES=""
directory=$R
autostart=true
autorestart=true
stdout_logfile=$R/agent/out/nox_cpu_$1.log
stderr_logfile=$R/agent/out/nox_cpu_$1.err
CFG
}
onnx e5        8120 embed e5-small/model_int8.onnx
onnx rerank    8121 score mmarco-rerank/model.onnx
onnx nli       8122 score rubert-nli/model.onnx
onnx sentiment 8123 score rubert-sentiment/model.onnx
onnx vad       8124 infer silero-vad/model.onnx
gguf critic    8125 qwen35-4b-critic/model.gguf 6 4096
gguf drafter   8126 qwen35-0.8b/model.gguf 3 4096
# 8127+ резерв (smart-turn работает как библиотека cpu_serve/turn_detect.py, службы нет — кандидат)
supervisorctl reread 2>&1 | tail -2; supervisorctl update 2>&1 | tail -3
supervisorctl status 2>/dev/null | grep nox_cpu_
