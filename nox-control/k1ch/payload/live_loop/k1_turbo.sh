#!/usr/bin/env bash
# ЗАПУСКАЕТ ВЛАДЕЛЕЦ в терминале K1.  bash k1_turbo.sh  — ускорить;  bash k1_turbo.sh back <папка копий> — вернуть.
# Писатель кода переезжает с процессора на видеокарту, T-pro останавливается (освобождает ~23 ГБ),
# число слотов подбирается по факту: сколько влезает с резервом 3 ГиБ. Не поднялось — откат.
set -u
A=/etc/supervisor/conf.d/nox_role_analyze.conf; Y=/workspace/nox/swap/nox_cascade_draft_recovery.yaml
O=/workspace/nox/staging/selfwrite; D=/workspace/nox/staging/live_loop_par; CPU_BIN=/workspace/nox/bin/ik_llama-server.static
free_mib() { nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | head -1; }
ask() { curl -s -m 200 "127.0.0.1:$1/v1/chat/completions" -H 'Content-Type: application/json' -d "{\"model\":\"$2\",\"max_tokens\":8,\"messages\":[{\"role\":\"user\",\"content\":\"1+1\"}]}" | grep -q '"choices"'; }
wait_ok() { for i in $(seq 1 30); do
  [ "$1" = 8111 ] && supervisorctl status nox_role_analyze | grep -qE "FATAL|BACKOFF|EXITED" && return 1
  curl -sf -m 5 "127.0.0.1:$1/health" >/dev/null && ask "$1" "$2" && return 0; sleep 6; done; return 1; }
apply_writer() { supervisorctl reread >/dev/null; supervisorctl update nox_role_analyze >/dev/null; supervisorctl restart nox_role_analyze >/dev/null; }
apply_body() { supervisorctl restart nox_cascade_draft_recovery >/dev/null; }
start_swarm() { rm -f "$O/parallel.stop"; cd "$D" && setsid nohup nice -n 19 python3 swarm_parallel.py --par 200 --max 100000 --budget 259200 > "$O/parallel_body.log" 2>&1 < /dev/null & }
restore() { cp "$1/a.conf" "$A"; cp "$1/y.yaml" "$Y"; cp "$1/gates.json" "$O/gates.json" 2>/dev/null; apply_writer; apply_body; supervisorctl start nox_role_think >/dev/null; }
chat_probe() { # $1 = файл: три вопроса в настоящий чат, ответы и время
  : > "$1"; i=0
  for q in "Объясни, почему небо голубое, подробно и по шагам." "У меня 3 ящика, в каждом по 4 коробки, в коробке 5 деталей, 7 деталей бракованы. Сколько годных? Покажи ход." "Составь план из 5 шагов, как ускорить медленный Python-скрипт."; do
    i=$((i+1)); echo "=== $i. $q" >> "$1"
    curl -s -m 240 -w "\n[время %{time_total} с, код %{http_code}]\n" -H 'Content-Type: application/json' -d "{\"conversation_id\":\"turbo_$(date +%s)_$i\",\"message\":\"$q\"}" http://127.0.0.1:8091/api/turn | python3 -c 'import sys,json
for l in sys.stdin:
    try: e=json.loads(l)
    except Exception: print(l.strip()); continue
    if e.get("t")=="delta": print(e.get("text",""),end="")
print()' >> "$1"
  done
}
if [ "${1:-}" = back ]; then touch "$O/parallel.stop"; flock -w 1800 "$O/parallel.lock" true; restore "$2"; start_swarm; echo "вернул из $2"; exit 0; fi

grep -q "^command=$CPU_BIN " "$A" || { echo "настройки писателя уже изменены: сначала верните их (back <папка первой копии>)"; exit 1; }
B=$O/turbo_backup_$(date -u +%Y%m%dT%H%M%SZ); mkdir -p "$B" && cp "$A" "$B/a.conf" && cp "$Y" "$B/y.yaml" || exit 1
cp "$O/gates.json" "$B/gates.json" 2>/dev/null
echo "замер чата ДО"; chat_probe "$B/chat_before.txt"
echo "останавливаю рой (доделает начатое, до 30 мин)"; touch "$O/parallel.stop"; flock -w 1800 "$O/parallel.lock" true || { echo "рой не остановился, ничего не менял"; rm -f "$O/parallel.stop"; exit 1; }
trap 'echo "прервано: возвращаю как было"; restore "$B"; start_swarm; exit 1' INT TERM HUP
supervisorctl stop nox_role_think
WN=0
for N in 16 12 8 4 2 1; do
  cp "$B/a.conf" "$A"
  sed -i -E "s#^command=$CPU_BIN#command=/workspace/nox/bin/llama-server#; s# -rtr##; s# -khad##; s# -ncmoe [0-9]+##; s# -c [0-9]+ --parallel [0-9]+# -c $((N*4096)) --parallel $N#" "$A"
  echo "писатель на видеокарте: $N слотов"; apply_writer
  if wait_ok 8111 nox-a1 && [ "$(free_mib)" -ge 3072 ]; then WN=$N; break; fi
  echo "  не влезло (свободно $(free_mib) МиБ)"
done
if [ "$WN" = 0 ]; then echo "ОТКАТ писателя"; restore "$B"; start_swarm; exit 1; fi
BN=2
for N in 8 6 4; do
  sed -i -E "s#--parallel [0-9]+#--parallel $N#; s# -c [0-9]+# -c $((N*8192))#" "$Y"
  echo "BODY: $N слотов"; apply_body
  if wait_ok 8104 nox && [ "$(free_mib)" -ge 3072 ]; then BN=$N; break; fi
  cp "$B/y.yaml" "$Y"; apply_body; wait_ok 8104 nox
done
printf '{"8110": 4, "8111": %s, "6020": %s}\n' "$WN" "$BN" > "$O/gates.json"
echo "замер чата ПОСЛЕ"; chat_probe "$B/chat_after.txt"
start_swarm
echo "--- ДО ---"; cat "$B/chat_before.txt"; echo "--- ПОСЛЕ ---"; cat "$B/chat_after.txt"
echo "Если ответы стали хуже или медленнее — выполните команду отката ниже."
echo "ГОТОВО: писатель $WN слотов на видеокарте, BODY $BN. T-pro остановлен."
echo "Вернуть как было: bash $O/../live_loop_par/k1_turbo.sh back $B"
