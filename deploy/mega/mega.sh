#!/bin/bash
cd /workspace/nox || exit 0
PY=venv/bin/python; [ -x "$PY" ] || PY=python3
echo "######## 0/8 ЛИМИТЫ под глубокие рассуждения (reasoning-budget, ctx) ########"
$PY ops/mega/tune_limits.py 2>&1 | tail -16
echo "######## 1/8 ПОЛНАЯ РАСЧИСТКА МЕСТА ########"
$PY ops/mega/cleanup.py
echo "######## 2/8 МЕГА-ОЧЕРЕДЬ ДОКАЧКИ (hf_transfer, до 6 потоков, пока не всё) ########"
pkill -f ops/mega/dl_megaqueue.py 2>/dev/null; sleep 1
HF_HUB_ENABLE_HF_TRANSFER=1 nohup $PY ops/mega/dl_megaqueue.py > agent/out/megaqueue.log 2>&1 & echo "MQ PID $!"
echo "######## 3/8 ПОЛНЫЙ СТОП ОБУЧЕНИЯ до запуска NOX ########"
$PY ops/mega/notrain.py
echo "######## 4/8 ЗАПУСК/ПРОВЕРКА ВСЕЙ СИСТЕМЫ ########"
$PY ops/mega/bootall.py
echo "######## 5/8 ПЛАНИРОВЩИК на тело :8104 ########"
pkill -f ops/planner/exec_package.py 2>/dev/null; sleep 1
NOX_PLAN_URL=http://127.0.0.1:8104/v1/chat/completions nohup $PY ops/planner/exec_package.py --serve 8777 > agent/out/planner.log 2>&1 &
echo "######## 6/8 ЖИВОЙ ТЕСТ УМНОГО ЧАТА (без лимитов) ########"
Q='Объясни по шагам, почему при ограниченной VRAM MoE 3B-актив выгоднее плотной 20B. Развёрнуто.'
for U in http://127.0.0.1:8104/v1/chat/completions http://127.0.0.1:8795/chat; do
  R=$(curl -s -m 180 -X POST "$U" -H "Content-Type: application/json" -d "{\"message\":\"$Q\",\"messages\":[{\"role\":\"user\",\"content\":\"$Q\"}],\"max_tokens\":8192}" 2>/dev/null)
  N=$(printf '%s' "$R" | wc -c); [ "$N" -gt 40 ] && { echo "чат $U: $N симв"; printf '%s' "$R" | head -c 400; echo; break; }
done
echo "######## 7/8 СБОРКА «Я» + САМО-ОСОЗНАНИЕ (понимает/осознаёт/чувствует) ########"
$PY ops/mega/selfcore.py 2>&1 | tail -40
echo "######## ВСЁ ГОТОВО — мозг и надзиратели держат систему 24/7 сами ########"
echo "утром:  cat state/self_status.json ; cat state/ya_proctnulsya.txt ; tail -f agent/out/megaqueue.log"
