#!/bin/bash
grep -A3 "program:caddy" /etc/supervisor/conf.d/*.conf | grep command | cut -c1-200
for cf in /etc/caddy/Caddyfile /workspace/nox/config/Caddyfile /workspace/nox/web/Caddyfile; do [ -f $cf ] && { echo "== $cf"; grep -nE "^[^ #].*\{|reverse_proxy|root |file_server|8081|8080" $cf | head -20 | cut -c1-150; }; done
for p in 1111 6006 8384 18091 18092 8080 8081; do echo -n "$p "; curl -s -m 5 -o /dev/null -w "%{http_code} %{size_download}\n" http://127.0.0.1:$p/; done
