#!/usr/bin/env bash
# СВОД на ЖИВЫХ моделях (ничего не грузим -> быстро, без OOM).
# Находит порты уже поднятых: тело + Opus + coder. Спрашивает -> сводит голосом NOX.
set -u
N=/workspace/nox
Q="${1:-Чем ты, NOX, можешь удивить создателя? Ответь глубоко и предложи что-то сверх.}"
port(){ local p; p=$(pgrep -f "$1"|head -1); [ -n "$p" ] && tr '\0' ' ' </proc/"$p"/cmdline 2>/dev/null|grep -oE 'port [0-9]+'|awk '{print $2}'; }
BODY=$(port 'body/unsloth/Qwen3.6-35B'); OPUS=$(port 'Opus-abliterated'); CODER=$(port 'Qwen3-Coder-30B')
echo "живые модели -> тело=:$BODY  Opus=:$OPUS  coder=:$CODER"
payload(){ python3 -c 'import json,sys;print(json.dumps({"messages":[{"role":"user","content":sys.argv[1]}],"max_tokens":int(sys.argv[2]),"temperature":0.6}))' "$1" "$2"; }
ask(){ [ -z "$1" ] && { echo ""; return; }
  curl -s --max-time 180 "http://127.0.0.1:$1/v1/chat/completions" -H 'Content-Type: application/json' -d "$2" \
   | python3 -c 'import sys,json
try:
 m=json.load(sys.stdin)["choices"][0]["message"]; print((m.get("content") or m.get("reasoning_content") or "").strip())
except Exception as e: print("")'; }
echo "=== ВОПРОС ==="; echo "$Q"
A_BODY=$(ask "$BODY" "$(payload "$Q" 400)")
A_OPUS=$(ask "$OPUS" "$(payload "$Q" 400)")
echo; echo "--- тело (NOX) ---"; echo "${A_BODY:0:350}"
echo; echo "--- Opus (советник) ---"; echo "${A_OPUS:0:350}"
FUSE="Вопрос: $Q
Ниже два ответа. Сведи лучшее из них в ОДИН развёрнутый умный ответ от первого лица, своим голосом, без упоминания советников. Добавь глубину и предложи что-то сверх ожиданий.
[Ответ A]
$A_BODY
[Ответ B]
$A_OPUS"
echo; echo "=== СВОД · голос NOX ==="
FUSED=$(ask "${OPUS:-$BODY}" "$(payload "$FUSE" 700)")
echo "$FUSED"
mkdir -p "$N/state/progress"
python3 -c 'import json,sys,time;open(sys.argv[1],"a").write(json.dumps({"ts":time.time(),"q":sys.argv[2],"body":sys.argv[3][:1000],"opus":sys.argv[4][:1000],"fused":sys.argv[5][:2000]},ensure_ascii=False)+"\n")' \
 "$N/state/progress/council_journal.jsonl" "$Q" "$A_BODY" "$A_OPUS" "$FUSED" 2>/dev/null
echo; echo "Готово. Свод на живых моделях — быстро, без OOM. Записано в журнал (для ночного поглощения)."
