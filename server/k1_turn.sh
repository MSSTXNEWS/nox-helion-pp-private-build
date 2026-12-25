cd /workspace/nox
echo == TURN
curl -s -N -m 90 -w '\n[%{http_code} %{time_total}s]' -X POST http://127.0.0.1:8091/api/turn -H 'Content-Type: application/json' -H 'Origin: http://127.0.0.1:8091' -d '{"conversation_id":"qa-diag-1225","message":"Сколько будет 17*23? Объясни.","mode":"instant","length":"normal"}' | cut -c1-260 | awk 'NR<=8{print} {l[NR]=$0} END{for(i=NR-5;i<=NR;i++) if(i>8) print l[i]; print "lines",NR}'
echo == STATE; ls -t state/web state/web/* 2>/dev/null | head -14
echo == OFF; ls state/*.off 2>/dev/null | tr '\n' ' '; echo
grep -n -E "def _k1_fast_ok" -A20 web/pkg/server/chat_core.py | cut -c1-200
