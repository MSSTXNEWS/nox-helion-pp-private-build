echo "K1: q32g_scan"
export RUNNER_TRACKING_ID=""
S=/workspace/nox/state
echo "md5 $(md5sum < /workspace/nox/web/pkg/server/chat_core.py | cut -c1-32)"; date -u +%T
echo "== stages tail"; tail -14 $S/chat_stages.log | cut -c1-230
echo "== gate log tail"; tail -8 $S/chat_gate.log | cut -c1-200
echo "== fast log tail"; tail -10 $S/chat_fast.log | cut -c1-120
echo "== slots"; curl -s -m 5 http://127.0.0.1:8104/slots | python3 -c "import json,sys;d=json.load(sys.stdin);print([(s['id'],s.get('is_processing')) for s in d])"
echo "== gpu/procs"; nvidia-smi --query-gpu=utilization.gpu,memory.used --format=csv,noheader 2>/dev/null; uptime; ps -eo pid,ni,pcpu,args --sort=-pcpu | head -6 | cut -c1-150
echo "== test procs"; pgrep -fa "q32f_t.py|persona_exam" | cut -c1-80
echo END
