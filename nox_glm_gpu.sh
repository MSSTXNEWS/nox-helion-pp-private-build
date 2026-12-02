#!/usr/bin/env bash
# Быстрый GPU-тест GLM: поднять на видеокарте, спросить, показать И content И reasoning_content.
set -u
N=/workspace/nox
LS="$N/bin/llama-server"; [ -x "$LS" ] || LS="$(command -v llama-server || true)"
[ -x "$LS" ] || { echo "llama-server не найден"; exit 1; }
G=$(ls "$N"/models/big/council/glm-4.7-flash/*.gguf 2>/dev/null | head -1)
[ -z "$G" ] && { echo "нет gguf GLM"; exit 1; }
P=8195
echo "поднимаю GLM на GPU (:$P): $G"
setsid nohup "$LS" -m "$G" --host 127.0.0.1 --port "$P" -ngl 99 -c 4096 --jinja --reasoning-format none >/tmp/glm_gpu.log 2>&1 &
echo "жду готовности (GPU-загрузка ~20-60 сек)..."
ok=0
for i in $(seq 1 40); do curl -sf "http://127.0.0.1:$P/health" >/dev/null 2>&1 && { ok=1; echo "готов"; break; }; sleep 3; done
if [ "$ok" = 0 ]; then echo "НЕ поднялся — лог:"; tail -15 /tmp/glm_gpu.log; exit 0; fi
echo "--- ВОПРОС ---"
curl -s "http://127.0.0.1:$P/v1/chat/completions" -H 'Content-Type: application/json' \
 -d '{"messages":[{"role":"user","content":"Коротко по-русски: три сильные стороны открытой reasoning-модели как советника."}],"max_tokens":450,"temperature":0.6}' \
 | python3 -c 'import sys,json
try:
 d=json.load(sys.stdin); m=d["choices"][0]["message"]
 print("CONTENT:", (m.get("content") or "<пусто>")[:900])
 print("REASONING:", (m.get("reasoning_content") or "<нет>")[:400])
except Exception as e:
 print("parse err:", e); print(sys.stdin.read()[:500])'
echo "--- лог (хвост) ---"; tail -6 /tmp/glm_gpu.log
echo "GLM остаётся на :$P. Стоп: pkill -f \"port $P\""
