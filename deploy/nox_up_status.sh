#!/bin/bash
# nox_up_status.sh — собирает чёткий статус в control_reports/up_status.txt (перезапись). Только чтение + лёгкие пробы.
R=/workspace/nox/control_reports; T=$R/up_status.tmp; O=$R/up_status.txt
rm -f $R/.up_bad
mkdir -p $R; BAD=""
{
echo "=== NOX UP STATUS $(date -u +%FT%TZ) ==="
echo "--- порты"
for p in 8104:body 8790:razum 8793:gateway 8080:web; do n=${p#*:}; q=${p%%:*}
  if (ss -ltn 2>/dev/null || netstat -ltn 2>/dev/null) | grep -qE "[:.]$q[[:space:]]"; then echo "$q $n: LISTEN"; else echo "$q $n: НЕТ"; echo "$n" >> $R/.up_bad; fi; done
echo "--- роли :8790/health"
curl -s -m 10 http://127.0.0.1:8790/health | head -c 1500; echo
echo "--- совет /chat"
for d in 2 3; do
  r=$(curl -s -m 150 -H 'Content-Type: application/json' -d "{\"q\":\"Сравни два подхода к кэшированию, коротко.\",\"source\":\"owner\",\"depth\":$d}" http://127.0.0.1:8790/chat)
  if [ -z "$r" ]; then echo "depth $d: НЕТ ОТВЕТА/таймаут"; echo "chat_d$d" >> $R/.up_bad
  elif echo "$r" | grep -q council_empty; then echo "depth $d: council_empty"; echo "council_d$d" >> $R/.up_bad
  else echo "depth $d: OK $(echo "$r" | head -c 200 | tr '\n' ' ')"; fi
done
echo "--- supervisorctl"
S=$(supervisorctl status 2>&1); echo "$S"
RUN=$(echo "$S" | grep -c RUNNING); NOT=$(echo "$S" | grep -v RUNNING | grep -vE "^\s*$")
echo "RUNNING=$RUN не-RUNNING=$(echo "$NOT" | grep -c .)"
echo "$NOT" | grep -iE "razum|brain|gateway|web|body|llama|swap|poll|selfwork|bringup" | awk '{print $1}' >> $R/.up_bad
echo "--- диск"; df -h /workspace /dev/shm 2>&1
echo "--- gpu"; nvidia-smi --query-gpu=name,memory.used,memory.total,utilization.gpu --format=csv,noheader 2>&1 | head -4
echo "--- bringup.txt (tail 10)"; tail -n 10 $R/bringup.txt 2>&1
echo "--- мегаподъём: $(pgrep -f '[n]ox_bringup_all.py --apply' | head -1 | sed 's/^/pid /')"
if [ -s $R/.up_bad ]; then BAD=$(sort -u $R/.up_bad | tr '\n' ' '); fi
if [ -z "$BAD" ]; then echo "ВСЁ ПОДНЯТО: да"; else echo "ВСЁ ПОДНЯТО: частично/нет — не поднялось: $BAD"; fi
} > $T 2>&1
rm -f $R/.up_bad; mv -f $T $O
