echo "K1: v9_dbg"
for p in 8091 18091; do echo "== $p"; curl -s -m 40 -N -X POST http://127.0.0.1:$p/api/turn -H 'Content-Type: application/json' -d '{"conversation_id":"qa_v9_dbg","message":"Привет","mode":"fast","user_id":"owner","source":"voice"}' -w '\n%{http_code} %{time_starttransfer}s %{time_total}s\n' | cut -c1-200 | head -12; done
grep -n "NOX_WEB\|environment" /etc/supervisor/conf.d/nox_voice.conf | cut -c1-500
tail -5 /workspace/nox/logs/nox_voice.log | cut -c1-200
