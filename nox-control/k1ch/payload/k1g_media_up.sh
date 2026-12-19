#!/bin/bash
[ -e /workspace/nox/channel/STOP ] && { echo STOP; exit 0; }
F=$(df -BG --output=avail /workspace | tail -1 | tr -dc 0-9); echo free=${F}G; [ "$F" -lt 15 ] && { echo LOWDISK; exit 0; }
V=/workspace/nox/venv_comfy/bin
cp -n /workspace/nox/state/lanes_repo/nox-control/k1ch/payload/k1g_media_service.py /workspace/nox/state/k1g/media_service.py
cp /workspace/nox/state/lanes_repo/nox-control/k1ch/payload/k1g_media_service.py /workspace/nox/state/k1g/media_service.py
nice -n 19 $V/pip install -q 'transformers>=4.56,<5' 2>&1 | tail -3
$V/python -c "import transformers;from transformers import Sam2Model,Sam2Processor;print('tf',transformers.__version__,'sam2 import ok')" 2>&1 | tail -2
C=/etc/supervisor/conf.d; cp -a $C /workspace/nox/backups/k1g/conf.d_$(date +%s)
cat > $C/nox_gmedia.conf <<'Y'
[program:nox_gmedia]
command=/usr/bin/nice -n 10 /workspace/nox/venv_comfy/bin/python /workspace/nox/state/k1g/media_service.py
directory=/workspace/nox/state/k1g
autostart=true
autorestart=true
startretries=3
stopwaitsecs=15
stdout_logfile=/workspace/nox/logs/nox_gmedia.log
stderr_logfile=/workspace/nox/logs/nox_gmedia.err.log
stdout_logfile_maxbytes=10MB
stderr_logfile_maxbytes=10MB
Y
supervisorctl reread 2>&1 | tail -2; supervisorctl update nox_gmedia 2>&1 | tail -2; sleep 6
supervisorctl status nox_gmedia; curl -s -m4 http://127.0.0.1:8510/health; echo; tail -3 /workspace/nox/logs/nox_gmedia.err.log
