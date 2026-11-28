echo "K1: hc6"
echo "load=$(cut -d' ' -f1-3 /proc/loadavg) h8104=$(curl -s -o /dev/null -m 3 -w %{http_code} http://127.0.0.1:8104/health) slots_busy=$(curl -s -m 3 http://127.0.0.1:8104/slots | grep -o '"is_processing":true' | wc -l)"
echo "procs persona_exam=$(pgrep -fc persona_exam) q32ab=$(pgrep -fc q32ab) q33ab=$(pgrep -fc q33ab) e7=$(pgrep -fc weekly_exam) draw=$(pgrep -fc draw_skill) br=$(pgrep -fc body_restart)"
t=$(date +%s.%N); R=$(curl -s -m 60 -N http://127.0.0.1:18091/api/turn -H 'Content-Type: application/json' -d '{"text":"кто ты","message":"кто ты","cid":"qa-hc6","user_id":"qa_hc6"}' | head -c 4000); e=$(date +%s.%N)
echo "turn_bytes=${#R} secs=$(echo "$e - $t" | bc) events=$(echo "$R" | grep -oE '"t":"[a-z_]+"|"type":"[a-z_]+"' | sort | uniq -c | tr '\n' ' ')"
echo "turn_code=$(curl -s -o /dev/null -m 10 -w %{http_code} -X POST http://127.0.0.1:18091/api/turn -H 'Content-Type: application/json' -d '{}')"
tail -n 5 /workspace/nox/state/chat_stages.log 2>/dev/null | grep -oE "(path|total|gen|final)=[^ ]+" | tr '\n' ' '; echo
echo END
