#!/bin/bash
# Ставит лидер K1. Только копирует файл и добавляет ОДНУ supervisor-службу. EXEC_ENABLED не трогает.
set -e
B=/workspace/nox/channel; mkdir -p $B/cl
cp "$(dirname "$0")/nox_cl_lanes.py" $B/ && chmod 755 $B/nox_cl_lanes.py
CFG=${NOX_RCLONE_CFG:-/workspace/nox/secrets/drive_media_gdrive.conf}
REM='gdrive,root_folder_id=15as1momOE0ucXnTkg6OyJhp9k7UBNPEp:'
cat > /etc/supervisor/conf.d/nox_cl_lanes.conf <<S
[program:nox_cl_lanes]
command=/usr/bin/env python3 -B $B/nox_cl_lanes.py
environment=CL_BASE="$B/cl",CL_CHAN="$B",CL_REMOTE="$REM",RCLONE_CONFIG="$CFG",CL_LANES="10",CL_REPO="${CL_REPO:-}"
autostart=true
autorestart=true
stdout_logfile=$B/cl/lanes.log
stderr_logfile=$B/cl/lanes.err
S
supervisorctl reread && supervisorctl update nox_cl_lanes
sleep 5; supervisorctl status nox_cl_lanes
