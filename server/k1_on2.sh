cd /workspace/nox
C=config/foreground_cascade.v1.json; B=config/foreground_cascade.v1.json.before-owner-20261225
echo == CASCADE
[ -f $B ] && sed -i 's/"enabled": false/"enabled": true/' $C
curl -s -N -m 120 -X POST http://127.0.0.1:8091/api/turn -H 'Content-Type: application/json' -H 'Origin: http://127.0.0.1:8091' -d '{"conversation_id":"qa-on2","message":"Объясни подробно, чем атом отличается от молекулы, и приведи два примера каждого.","mode":"auto","length":"normal"}' | grep -E "cascade_unavailable|\"error\"" | head -3 | cut -c1-400
cp -p $B $C; grep -o '"enabled": *[a-z]*' $C
echo == MAIN
P=web/site/chat-dc.html; O=web/site/chat-dc.before-rz.html
if [ -f $P ] && [ -f web/site/rz/index.html ]; then
 [ -f $O ] || cp -p $P $O
 printf '<!doctype html><meta charset="utf-8"><title>NOX</title><script>location.replace("/web/rz/"+(location.hash||"#/chat"))</script><a href="/web/rz/">NOX</a>\n' > $P
 ls -l $P $O
 curl -s http://127.0.0.1:8091/web/chat-dc.html | head -c 200; echo
 curl -s -o /dev/null -w 'rz=%{http_code} ' http://127.0.0.1:8091/web/rz/; curl -s -o /dev/null -w 'old=%{http_code}\n' http://127.0.0.1:8091/web/chat-dc.before-rz.html
else echo MISSING $P; fi
