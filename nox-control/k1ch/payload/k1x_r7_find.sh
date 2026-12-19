#!/bin/bash
for b in node npm npx; do echo $b: $(command -v $b) $(ls /usr/local/bin/$b /usr/bin/$b /opt/*/bin/$b /root/.nvm/versions/node/*/bin/$b /venv/main/bin/$b 2>/dev/null | head -2); done
ls /workspace/nox/pkg_web 2>/dev/null | head -3; ls /workspace/nox/state/k1x_dl | head -30
supervisorctl status | awk '{print $1,$2}' | grep -i -E 'autopilot|web_server|promoter'
ls /etc/supervisor/conf.d | grep -i auto; ls /workspace/nox/ops/autopilot /workspace/nox/state/autopilot 2>&1 | head
