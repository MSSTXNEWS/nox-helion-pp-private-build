#!/bin/bash
# Run on K1 (Jupyter terminal) from the folder where nox_drive_channel.py was extracted.
# Uses the EXISTING rclone config (no new Google authorization).
set -e
CFG=${NOX_RCLONE_CFG:-/workspace/nox/secrets/drive_media_gdrive.conf}
REM='gdrive,root_folder_id=15as1momOE0ucXnTkg6OyJhp9k7UBNPEp:'
B=/workspace/nox/channel; mkdir -p $B
cp "$(dirname "$0")/nox_drive_channel.py" $B/ && chmod 755 $B/nox_drive_channel.py
command -v rclone >/dev/null || { echo "rclone not found"; exit 2; }
[ -f "$CFG" ] || { echo "no config $CFG"; exit 2; }
echo "--- Drive check (must list IN, OUT, DONE):"
RCLONE_CONFIG=$CFG rclone lsd "$REM" || { echo "DRIVE_CHECK_FAILED"; exit 3; }
echo "--- write test:"
echo ok | RCLONE_CONFIG=$CFG rclone rcat "${REM}OUT/write_test.txt" || { echo "DRIVE_WRITE_FAILED (config is read-only or other scope)"; exit 3; }
cat > /etc/supervisor/conf.d/nox_drive_channel.conf <<S
[program:nox_drive_channel]
command=/usr/bin/env python3 -B $B/nox_drive_channel.py run
environment=NOXCH_BASE="$B",NOXCH_REMOTE="$REM",NOXCH_POLL="30",RCLONE_CONFIG="$CFG"
autostart=true
autorestart=true
stdout_logfile=$B/channel.log
stderr_logfile=$B/channel.err
S
supervisorctl reread && supervisorctl update
sleep 8; python3 $B/nox_drive_channel.py status | head -3
echo "channel installed; exec mode OFF (touch $B/EXEC_ENABLED to allow type=sh)"
