#!/bin/bash
P=/workspace/nox/web/pkg/server
for r in graphics/upscale graphics/segment graphics/flow graphics/submit music/stems video/upload video/render media/file subtitles voice/status; do echo "## $r: $(grep -n "v7/$r" $P/web_server.py $P/service_routes_v7.py 2>/dev/null | head -4 | cut -c1-150 | tr '\n' ';')"; done
for fn in $(grep -o -E 'def _(k1[a-z0-9_]+|v7_(graphics|music|video|media)[a-z0-9_]*)' $P/web_server.py | awk '{print $2}' | sort -u | head -14); do L=$(grep -n "def $fn" $P/web_server.py | head -1 | cut -d: -f1); echo "---- $fn @$L"; sed -n "$((L+1)),$((L+14))p" $P/web_server.py | grep -E "json|Content|get\(|\[\"|\['|\b(40[0-9]|50[0-9])\b|_j\(|_proxy|raw" | cut -c1-170 | head -9; done
