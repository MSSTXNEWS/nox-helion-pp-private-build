cd /workspace/nox
echo == CFG; cat config/foreground_cascade.v1.json | head -60
echo == CODE; F=$(find . -maxdepth 4 -name foreground_cascade_v1.py -not -path "*/venv/*" | head -1); echo $F; grep -n -A14 "^def config" $F | cut -c1-170
echo == CONV; grep -n -E "/api/conv|def do_GET" -A3 web/pkg/server/web_server.py | cut -c1-170 | head -40
