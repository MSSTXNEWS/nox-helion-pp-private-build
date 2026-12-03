#!/bin/bash
# Почему ask() к советникам падает, хотя swap их отдаёт. Прямой вызов + лог llama-swap + advisor_serve.sh + VRAM.
cd /workspace/nox 2>/dev/null || exit 1
PY=/workspace/nox/venv/bin/python; [ -x "$PY" ] || PY=python3

echo "==== 1) VRAM сейчас (тело на карте? сколько свободно?) ===="
nvidia-smi --query-gpu=memory.total,memory.used,memory.free --format=csv,noheader 2>/dev/null
nvidia-smi --query-compute-apps=pid,used_memory,process_name --format=csv,noheader 2>/dev/null | head

echo "==== 2) advisor_serve.sh (чем запускается советник) ===="
sed -n '1,60p' ops/advisor_serve.sh 2>/dev/null || echo "нет ops/advisor_serve.sh"

echo "==== 3) ПРЯМОЙ вызов лёгкого советника adv-qwen3-30b-a3b (A3B, грузится быстро) ===="
echo "(ждём до 200с: первый вызов грузит модель в VRAM)"
RB=$(curl -s -m200 -w '\nHTTP %{http_code} time %{time_total}s' http://127.0.0.1:8200/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"adv-qwen3-30b-a3b","messages":[{"role":"user","content":"ответь одним словом: привет"}],"max_tokens":16}' 2>&1)
echo "$RB" | tail -c 600

echo ""
echo "==== 4) ПРЯМОЙ вызов adv-opus-35b (старший совет) ===="
RO=$(curl -s -m240 -w '\nHTTP %{http_code} time %{time_total}s' http://127.0.0.1:8200/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"adv-opus-35b","messages":[{"role":"user","content":"ответь одним словом: привет"}],"max_tokens":16}' 2>&1)
echo "$RO" | tail -c 600

echo ""
echo "==== 5) ЛОГ llama-swap: как грузился советник (ошибки загрузки/краш) ===="
LOGDIR=$(ls -d /workspace/nox/logs 2>/dev/null)
ls -t $LOGDIR/*swap* $LOGDIR/*upstream* 2>/dev/null | head -3
for L in $(ls -t $LOGDIR/*swap* 2>/dev/null | head -1); do echo "--- $L ---"; tail -n 40 "$L"; done
# llama-swap часто пишет логи апстрима в свой stdout под supervisor
supervisorctl tail -3000 nox_llama_swap stdout 2>/dev/null | tail -45

echo "FIX_ADVISOR_DIAG_DONE"
