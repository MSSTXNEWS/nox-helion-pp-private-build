#!/bin/bash
echo "conf:"; grep ^command= /etc/supervisor/conf.d/nox_role_analyze.conf | cut -c1-160
echo "bak:"; grep ^command= /workspace/nox/swap/conf_backup/nox_role_analyze.conf | cut -c1-160
supervisorctl tail nox_role_analyze stderr 2>&1 | tail -5 | cut -c1-200
cp /workspace/nox/swap/conf_backup/nox_role_analyze.conf /etc/supervisor/conf.d/nox_role_analyze.conf
supervisorctl reread >/dev/null; supervisorctl update nox_role_analyze; supervisorctl start nox_role_analyze
sleep 45; supervisorctl status nox_role_analyze; curl -s -m 5 -o /dev/null -w "A1 health %{http_code}\n" http://127.0.0.1:8111/health
free -g | sed -n 2p
