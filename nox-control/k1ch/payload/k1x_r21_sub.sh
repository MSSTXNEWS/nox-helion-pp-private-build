P=/workspace/nox/web/pkg/server
grep -n -i -E "subtitles" $P/web_server.py | head -12
F=$(find /workspace/nox -name 'stt_ingress_v1*.py' -not -path '*/node_modules/*' 2>/dev/null | head -2); echo "ingress: $F"
for f in $F; do grep -n -i -E "get\(.file|'file'|\"file\"|'audio'|\"audio\"|filename=|name=|multipart|FILE_FIELD|field" $f | head -14; done
L=$(grep -n -i 'def _v7_subtitles' $P/web_server.py | head -1 | cut -d: -f1); [ -n "$L" ] && sed -n "${L},$((L+30))p" $P/web_server.py | cut -c1-170
