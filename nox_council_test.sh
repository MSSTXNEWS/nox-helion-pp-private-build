#!/usr/bin/env bash
# Безопасный тест советников: поднять на CPU (-ngl 0, VRAM не трогаем), спросить, показать ответ, выключить.
set -u
N=/workspace/nox
LS="$N/bin/llama-server"; [ -x "$LS" ] || LS="$(command -v llama-server || true)"
[ -x "$LS" ] || { echo "llama-server не найден"; exit 1; }

test_one(){ # name port
  local name="$1" port="$2" g pid i
  g=$(ls "$N"/models/big/council/"$name"/*00001*.gguf 2>/dev/null | head -1)
  [ -z "$g" ] && g=$(ls "$N"/models/big/council/"$name"/*.gguf 2>/dev/null | head -1)
  [ -z "$g" ] && { echo "[нет gguf] $name"; return; }
  echo "=== $name ==="; echo "файл: $g"
  setsid nohup "$LS" -m "$g" --host 127.0.0.1 --port "$port" -ngl 0 -c 4096 --jinja >"/tmp/ls_$name.log" 2>&1 &
  pid=$!
  for i in $(seq 1 80); do curl -sf "http://127.0.0.1:$port/health" >/dev/null 2>&1 && break; sleep 3; done
  curl -s "http://127.0.0.1:$port/v1/chat/completions" -H 'Content-Type: application/json' \
    -d '{"messages":[{"role":"user","content":"Коротко по-русски, одним предложением: чем ты силён как советник?"}],"max_tokens":160,"temperature":0.6}' \
    | python3 -c 'import sys,json
try:
 d=json.load(sys.stdin); print("ОТВЕТ:", d["choices"][0]["message"]["content"].strip())
except Exception as e:
 print("(нет ответа — см /tmp/ls_'"$name"'.log)")' 2>/dev/null
  kill "$pid" 2>/dev/null; sleep 2
}

test_one glm-4.7-flash 8191
test_one huihui-opus-35b 8192
echo "=== Готово ==="
echo "Если оба ответили по-русски — советники рабочие. Пришли вывод Claude."
