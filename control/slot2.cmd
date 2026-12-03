# slot2: NOX веб+чат жёстко на 127.0.0.1:8080 для SSH-туннеля (-L ...:localhost:8080)
cd /workspace/nox || exit 0
echo "==== NOX WEB 8080 $(date -u +%FT%TZ) ===="
# на случай если службы ещё не подняты — быстрый пинок мозгу/студиям
supervisorctl start razum studii 2>/dev/null | tail -2
bash control_repo/deploy/serve_web_8080.sh 2>&1 | tail -25
echo "==== WEB 8080 DONE ===="
