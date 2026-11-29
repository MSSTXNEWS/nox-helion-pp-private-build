echo "K1: q32h_ttft"
export RUNNER_TRACKING_ID=""
echo "ttft last 25:"; grep "первый токен" /workspace/nox/state/chat_fast.log | tail -25 | awk '{print $3}' | tr '\n' ' '; echo
echo "conns to :8104: $(ss -tn state established '( dport = :8104 )' 2>/dev/null | tail -n +2 | wc -l)"; ss -tnp state established '( dport = :8104 )' 2>/dev/null | tail -n +2 | grep -o 'users:(("[^"]*",pid=[0-9]*' | sort | uniq -c
echo "slots:"; curl -s -m 5 http://127.0.0.1:8104/slots | python3 -c "import json,sys;[print(s['id'],s.get('is_processing'),s.get('n_ctx')) for s in json.load(sys.stdin)]"
echo "exam procs:"; pgrep -fa "persona_exam|weekly_exam|train_dpo|q32|inj_exam|nox_weekly" | cut -c1-110 | head
uptime; echo END
