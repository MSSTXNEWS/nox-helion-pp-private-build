#!/bin/bash
ss -ltnp 2>/dev/null | grep -E ":809[0-9] |:80 |:443 |:3000 |:8888 " | cut -c1-200
P=$(ss -ltnp 2>/dev/null | grep ":8091 " | grep -oE "pid=[0-9]+" | head -1 | cut -d= -f2)
echo "pid=$P"; ps -o pid,lstart,cmd -p "$P" | cut -c1-200
echo "cwd=$(readlink /proc/$P/cwd)"; tr '\0' '\n' < /proc/$P/environ 2>/dev/null | grep -E "^NOX_WEB|^NOX_SITE"
for u in "" web/ web/panel/panel.html web/site/panel/panel.html web/app/ site/panel/panel.html panel/panel.html; do echo "/$u $(curl -s -m 8 -o /dev/null -w '%{http_code} %{size_download} %{redirect_url}' http://127.0.0.1:8091/$u)"; done
grep -rnE "site/panel|/panel/|NOX_WEB_ROOT|8091" /workspace/nox/web/pkg/server/*.py /workspace/nox/web/*.sh /etc/supervisor* 2>/dev/null | head -12 | cut -c1-180
