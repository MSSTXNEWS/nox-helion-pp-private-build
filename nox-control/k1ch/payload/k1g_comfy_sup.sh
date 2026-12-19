#!/bin/bash
[ -e /workspace/nox/channel/STOP ] && { echo STOP; exit 0; }
F=$(df -BG --output=avail /workspace | tail -1 | tr -dc 0-9); echo free=${F}G; [ "$F" -lt 20 ] && { echo LOWDISK; exit 0; }
C=/etc/supervisor/conf.d
cat $C/nox_rerank.conf | head -20
mkdir -p /workspace/nox/backups/k1g; cp -a $C /workspace/nox/backups/k1g/conf.d_$(date +%s)
cat > $C/nox_comfy.conf <<'Y'
[program:nox_comfy]
command=/usr/bin/nice -n 10 /workspace/nox/venv_comfy/bin/python main.py --listen 127.0.0.1 --port 8188 --reserve-vram 3 --disable-smart-memory --disable-auto-launch --output-directory /workspace/nox/state/k1g/comfy_out
directory=/workspace/nox/ComfyUI
autostart=true
autorestart=true
startretries=3
stopwaitsecs=20
stdout_logfile=/workspace/nox/logs/nox_comfy.log
stderr_logfile=/workspace/nox/logs/nox_comfy.err.log
stdout_logfile_maxbytes=20MB
stderr_logfile_maxbytes=20MB
Y
mkdir -p /workspace/nox/state/k1g/comfy_out
supervisorctl reread 2>&1 | tail -3
supervisorctl update nox_comfy 2>&1 | tail -3
sleep 40
supervisorctl status nox_comfy
curl -s -m5 http://127.0.0.1:8188/system_stats | head -c 700; echo
tail -5 /workspace/nox/logs/nox_comfy.err.log | cut -c1-200
