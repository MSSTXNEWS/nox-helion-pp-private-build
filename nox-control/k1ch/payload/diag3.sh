#!/bin/bash
S=/workspace/nox/web/pkg/server/web_server.py
sed -n 600,628p $S | cut -c1-170
grep -nE "^(SITE|ROOT|WEB|STATIC)[A-Z_]* *=|SITE_DIR|site_dir" $S | head -10 | cut -c1-170
for u in "panel/sysbus.js" "panel.html" "app.js" "manifest.webmanifest" "panel/live/sysbus.json"; do echo "$u $(curl -s -m 8 -o /dev/null -w %{http_code} http://127.0.0.1:8091/$u)"; done
grep -E "panel" /workspace/nox/logs/web-services.log 2>/dev/null | tail -3 | cut -c1-200
