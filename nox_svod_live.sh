#!/usr/bin/env bash
# СВОД на ЖИВЫХ моделях (ничего не грузим -> быстро, без OOM).
# Берёт ТОЛЬКО GPU-резидентные (пропускает -ngl 0 пустышки). Русский финал.
set -u
N=/workspace/nox
Q="${1:-Чем ты, NOX, можешь удивить создателя? Ответь глубоко и предложи что-то сверх.}"
SYS='Ты — NOX. Отвечай ПО-РУССКИ, сразу финальным ответом, без англоязычных размышлений и без служебного текста. Коротко, глубоко, по делу.'
# порт GPU-процесса по шаблону (пропускаем -ngl 0)
port_gpu(){ local p c; for p in $(pgrep -f "$1" 2>/dev/null); do c=$(tr '\0' ' ' </proc/"$p"/cmdline 2>/dev/null); echo "$c"|grep -q -- '-ngl 0' && continue; echo "$c"|grep -oE 'port [0-9]+'|awk '{print $2}'|head -1; return; done; }
BODY=$(port_gpu 'body/unsloth/Qwen3.6-35B'); OPUS=$(port_gpu 'Opus-abliterated'); CODER=$(port_gpu 'Qwen3-Coder-30B')
echo "живые GPU-модели -> тело=:$BODY  Opus=:$OPUS  coder=:$CODER"
payload(){ python3 -c 'import json,sys;print(json.dumps({"messages":[{"role":"system","content":sys.argv[3]},{"role":"user","content":sys.argv[1]}],"max_tokens":int(sys.argv[2]),"temperature":0.6}))' "$1" "$2" "$SYS"; }
ask(){ [ -z "$1" ] && { echo ""; return; }
  curl -s --max-time 240 "http://127.0.0.1:$1/v1/chat/completions" -H 'Content-Type: application/json' -d "$2" \
   | python3 -c 'import sys,json
try:
 m=json.load(sys.stdin)["choices"][0]["message"]; c=(m.get("content") or "").strip()
 print(c if c else "("+(m.get("reasoning_content") or "пусто")[:200]+")")
except Exception as e: print("")'; }
echo "=== ВОПРОС ==="; echo "$Q"
A_BODY=$(ask "$BODY" "$(payload "$Q" 600)")
A_OPUS=$(ask "$OPUS" "$(payload "$Q" 600)")
echo; echo "--- тело (NOX) ---"; echo "${A_BODY:0:400}"
echo; echo "--- Opus (советник) ---"; echo "${A_OPUS:0:400}"
FUSE="Вопрос: $Q
Ниже два ответа советников. Сведи лучшее из них в ОДИН развёрнутый умный ответ ПО-РУССКИ от первого лица, своим голосом, без упоминания советников. Добавь глубину и предложи что-то сверх ожиданий.
[Ответ A]
$A_BODY
[Ответ B]
$A_OPUS"
echo; echo "=== СВОД · голос NOX ==="
FUSED=$(ask "${OPUS:-$BODY}" "$(payload "$FUSE" 800)")
echo "$FUSED"
mkdir -p "$N/state/progress"
python3 -c 'import json,sys,time;open(sys.argv[1],"a").write(json.dumps({"ts":time.time(),"q":sys.argv[2],"body":sys.argv[3][:1200],"opus":sys.argv[4][:1200],"fused":sys.argv[5][:2500]},ensure_ascii=False)+"\n")' \
 "$N/state/progress/council_journal.jsonl" "$Q" "$A_BODY" "$A_OPUS" "$FUSED" 2>/dev/null
echo; echo "Готово. Свод на живых GPU-моделях. В журнал записано (для ночного поглощения)."
