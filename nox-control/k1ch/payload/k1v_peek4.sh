N=/workspace/nox; W=$N/web/pkg/server/web_server.py
grep -n "STT\b\|TTS\b\|/stt/\|/tts/\|def _proxy\|def _j\b\|def _v7_health\b\|^import\|^from" $W | cut -c1-170 | head -50
echo ==; sed -n '/def _v7_vapid/,/+14p' $W | cut -c1-170 | head -20
echo ==; for p in 8093 8094; do curl -s -m 3 -o /dev/null -w "$p %{http_code}\n" http://127.0.0.1:$p/health; done
supervisorctl status 2>&1 | grep -i -E 'stt|tts|voice|web' | head
