#!/bin/bash
# read-only: где на K1 серверный API (nox_web_server / nox_api_bridge / web_chat_auth): конфиг supervisor, файл, каркас, маршруты /v7
N=/workspace/nox
for p in nox_web_server nox_api_bridge nox_web_chat_auth nox_model_proxy; do echo "== $p"; grep -h -A6 "^\[program:$p\]" /etc/supervisor/conf.d/*.conf 2>/dev/null | grep -E "^(command|directory|environment)" | cut -c1-260; done
echo "== v7 routes in code"; grep -rIn --include=*.py -E "/v7/(lexicon|moderation|scope|stop|market)" $N 2>/dev/null | grep -v -E "k1integ|_to_delete|node_modules|/venv/" | head -15 | cut -c1-220
echo "== frameworks"; for f in $(grep -h -A6 -E "^\[program:(nox_web_server|nox_api_bridge)\]" /etc/supervisor/conf.d/*.conf | grep -o -E "[A-Za-z0-9_./-]+\.py" | sort -u | head -4); do [ -e "$f" ] || f="$N/$f"; echo "-- $f $(wc -l < $f 2>/dev/null)"; grep -n -E "BaseHTTPRequestHandler|def do_GET|FastAPI\(|Flask\(|aiohttp|web\.Application|uvicorn" "$f" 2>/dev/null | head -6 | cut -c1-160; done
