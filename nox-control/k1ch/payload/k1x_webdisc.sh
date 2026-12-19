#!/bin/bash
# read-only: где web-root и кто слушает :8081 (деплой r3 — отдельным шагом после этого вывода)
grep -nE "root|:8081|file_server|reverse_proxy" /etc/caddy/Caddyfile /workspace/nox/config/Caddyfile* 2>/dev/null | head -15 | cut -c1-180
grep -A6 -E "program:nox_web_(server|frontend)" /etc/supervisor/conf.d/*.conf | grep -E "program|command|directory" | cut -c1-220
supervisorctl status nox_web_server nox_web_frontend caddy
ss -ltnp 2>/dev/null | grep -E ":8081|:80 |:443 " | cut -c1-140
for p in 8081; do curl -s -m 5 -o /dev/null -w "$p %{http_code}\n" http://127.0.0.1:$p/; done
