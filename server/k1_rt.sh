cd /workspace/nox/web/pkg/server
grep -n -o -E "['\"]/api/[a-z0-9_/]+['\"]?" web_server.py | sort -t: -k2 -u | awk -F: '{printf "%s:%s ",$1,$2}'; echo
grep -n -E "/api/conv" -A4 web_server.py | cut -c1-160 | head -30
