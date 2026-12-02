#!/usr/bin/env bash
# МЕГА: добор спецов -> поднять Совет (верными флагами) -> свод -> тест супер-ответа -> выключить.
# Безопасно: CPU (-ngl 0, VRAM/NOX не трогаем), временно. Рисование/тёплое/ядро не трогаются.
set -u
N=/workspace/nox
LS="$N/bin/llama-server"; [ -x "$LS" ] || LS="$(command -v llama-server || true)"
PY="$N/venv/bin/python"; [ -x "$PY" ] || PY=python3

echo "########## 1/4 ДОБОР СПЕЦОВ ##########"
curl -fsSL https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/ops-activate/nox_specialists_setup.sh -o "$N/ops/nox_specialists_setup.sh" && bash "$N/ops/nox_specialists_setup.sh" || echo "(спецы: часть пропущена по месту/токену — не критично для теста)"

echo "########## 2/4 ПОДНИМАЮ СОВЕТ (CPU, верные флаги) ##########"
gguf(){ ls "$N"/models/big/council/"$1"/*00001*.gguf 2>/dev/null | head -1 || ls "$N"/models/big/council/"$1"/*.gguf 2>/dev/null | head -1; }
start(){ # name port
  local g; g=$(gguf "$1"); [ -z "$g" ] && { echo "[нет] $1"; return 1; }
  echo "подъём $1 :$2  ($g)"
  setsid nohup "$LS" -m "$g" --host 127.0.0.1 --port "$2" -ngl 0 -c 4096 --jinja --reasoning-format none \
    >"/tmp/ls_$1.log" 2>&1 &
  echo $! > "/tmp/ls_$1.pid"
}
start glm-4.7-flash 8191
start huihui-opus-35b 8192
echo "жду готовности (до 6 мин на загрузку с диска)..."
for p in 8191 8192; do
  for i in $(seq 1 120); do curl -sf "http://127.0.0.1:$p/health" >/dev/null 2>&1 && { echo ":$p готов"; break; }; sleep 3; done
done

echo "########## 3/4 СВОД + ТЕСТ СУПЕР-ОТВЕТА ##########"
curl -fsSL https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/ops-activate/nox_council.py -o "$N/ops/nox_council.py"
"$PY" "$N/ops/nox_council.py" "Чем ты, NOX, можешь удивить создателя? Ответь глубоко и предложи что-то сверх."

echo "########## 4/4 ВЫКЛЮЧАЮ ТЕСТОВЫЕ СЕРВЕРЫ ##########"
for n in glm-4.7-flash huihui-opus-35b; do [ -f "/tmp/ls_$n.pid" ] && kill "$(cat /tmp/ls_$n.pid)" 2>/dev/null; done
echo "Готово. Это был безопасный тест свода (CPU, временно). Пришли вывод Claude — по нему врезаю связку в живой чат."
