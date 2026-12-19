P=/workspace/nox/web/pkg/server
sed -n 31,40p $P/service_routes_v7.py; sed -n 617,632p $P/service_routes_v7.py; sed -n 676,692p $P/service_routes_v7.py
echo ---WS; sed -n 520,531p $P/web_server.py; sed -n 964,971p $P/web_server.py
echo ---ST; ls /workspace/nox/state/health | head -12; head -c 500 /workspace/nox/state/health/_summary.json; echo
ls /workspace/nox/state | grep -i -E 'presence|events|routes'; ls /workspace/nox/state/presence* 2>/dev/null | head -5
