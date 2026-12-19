#!/bin/bash
P=/workspace/nox/web/pkg/server; H=/workspace/nox/ops/health/health_contract.py
wc -l $P/service_routes_v7.py $P/web_server.py $H
grep -n -E "^(def |class |@|ROUTES|import |from )|add_(get|route)|v7/" $P/service_routes_v7.py | head -60
grep -n -E "service_routes_v7|v7|def do_GET|aiohttp|flask|fastapi" $P/web_server.py | head -15
echo ---HC; grep -n -E "^(def |class )|LIVE|HOLD" $H | head -30
ls /workspace/nox/state | grep -i -E 'presence|health|event' | head
