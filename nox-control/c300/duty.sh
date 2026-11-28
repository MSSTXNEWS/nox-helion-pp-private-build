echo "K1: duty"
N=/workspace/nox; A=$N/agent/autotrain
echo "ts=$(date -u +%H:%M:%S) h8104=$(curl -s -o /dev/null -m 3 -w %{http_code} http://127.0.0.1:8104/health)"
echo "turn $(curl -s -o /dev/null -m 90 -w 'code=%{http_code} ttfb=%{time_starttransfer} total=%{time_total}' -X POST http://127.0.0.1:18091/api/turn -H 'Content-Type: application/json' -d '{"conversation_id":"qa-duty","message":"привет","mode":"auto","length":"normal","source":"full","user_id":"qa_duty"}')"
echo "vram_pct=$(nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader,nounits | awk -F', ' '{printf "%.1f",100*$1/$2}') disk_free_gb=$(df -BG --output=avail /workspace | tail -1 | tr -dc 0-9)"
echo "trainer_alive=$(pgrep -fc 'char_cycle|autotrain|train_dpo') cycle_log_age_s=$(( $(date +%s) - $(stat -c %Y $A/char_cycle.log 2>/dev/null || echo 0) )) cycle_nums=$(tail -n 1 $A/char_cycle.log 2>/dev/null | grep -oE '[0-9]+(/[0-9]+)?' | head -6 | tr '\n' ' ')"
echo "body_restart_procs=$(pgrep -fc body_restart) body_restart_log=$(grep -c body_restart $N/state/core/body_events.log 2>/dev/null)"
CC=$(find $N -name chat_core.py -not -path "*/archive/*" -not -path "*/node_modules/*" 2>/dev/null | head -1); echo "chat_core_md5=$(md5sum $CC | cut -c1-32)"
echo "safe_restart_exists=$([ -f $N/ops/body_safe_restart.sh ] && echo 1 || echo 0) supervisor=$(supervisorctl status nox_uptime 2>/dev/null | awk '{print $2}')"
echo END
