#!/bin/bash
# NOX K1 mega-install: fetch -> check Drive (with timeouts) -> install service -> verify -> upload report to Drive OUT.
# Usage (K1 Jupyter terminal): curl -fsSL <raw>/mega.sh | bash -s <commit-sha>
SHA=${1:?need commit sha}
B=/workspace/nox/channel; S=/workspace/nox/channel_src; mkdir -p "$B" "$S"
LOG=$S/mega.log; : > "$LOG"
exec > >(tee -a "$LOG") 2>&1
CFG=/workspace/nox/secrets/nox_channel_drive.conf
REM='nox_ch,root_folder_id=13FO35X-Y7592-qz6-32J1kl1eX4nJfPZ:'
R=https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/$SHA/nox-control/k1ch
F="--timeout 60s --contimeout 30s --retries 3 --low-level-retries 12 --drive-pacer-min-sleep 500ms"
RC() { timeout 240 env RCLONE_CONFIG="$CFG" rclone "$@" $F; }
step() { echo "=== $(date -u +%H:%M:%S) $*"; }
STATE=""
step "1 fetch"
for f in nox_drive_channel.py NOX_DRIVE_CHANNEL_SKILL.md; do
  curl -fsSL --max-time 60 "$R/$f" -o "$S/$f" || { echo "FETCH_FAIL $f"; STATE="$STATE FETCH_FAIL"; }
done
[ -s "$S/nox_drive_channel.py" ] && { cp "$S/nox_drive_channel.py" "$B/"; chmod 755 "$B/nox_drive_channel.py"; python3 -m py_compile "$B/nox_drive_channel.py" && echo "py_compile OK"; } 
step "2 env"
python3 --version; command -v rclone || { echo "NO_RCLONE"; STATE="$STATE NO_RCLONE"; }
[ -f "$CFG" ] && echo "config present" || { echo "NO_CONFIG $CFG"; STATE="$STATE NO_CONFIG"; }
[ -f "$CFG" ] && grep -q "scope = drive$" "$CFG" || { echo "CONFIG_SCOPE_NOT_FULL (need scope = drive in $CFG)"; STATE="$STATE SCOPE"; }
step "3 drive list"
RC lsd "$REM" | tee /tmp/lsd.out; LSD=${PIPESTATUS[0]}; echo "lsd rc=$LSD"; for d in IN OUT DONE; do grep -q " $d$" /tmp/lsd.out || { echo "MISSING_DIR $d"; LSD=9; }; done
step "4 drive write"
WR=1; for i in 1 2 3 4 5; do echo "ok $(date -u +%FT%TZ)" | RC rcat "${REM}OUT/write_test.txt"; WR=$?; echo "write try $i rc=$WR"; [ $WR -eq 0 ] && break; sleep 20; done
[ $LSD -ne 0 ] && STATE="$STATE LSD_FAIL"
[ $WR -ne 0 ] && STATE="$STATE WRITE_FAIL"
if [ $LSD -eq 0 ] && [ $WR -eq 0 ] && [ -s "$B/nox_drive_channel.py" ]; then
  step "5 service"
  if command -v supervisorctl >/dev/null && [ -d /etc/supervisor/conf.d ]; then
    cat > /etc/supervisor/conf.d/nox_drive_channel.conf <<S
[program:nox_drive_channel]
command=/usr/bin/env python3 -B $B/nox_drive_channel.py run
environment=NOXCH_BASE="$B",NOXCH_REMOTE="$REM",NOXCH_POLL="30",RCLONE_CONFIG="$CFG",RCLONE_LOW_LEVEL_RETRIES="12",RCLONE_DRIVE_PACER_MIN_SLEEP="500ms",NOXCH_HB_EVERY="120"
autostart=true
autorestart=true
stdout_logfile=$B/channel.log
stderr_logfile=$B/channel.err
S
    supervisorctl reread; supervisorctl update; SV=$?; echo "supervisor rc=$SV"
  else
    echo "no supervisor -> nohup"
    NOXCH_BASE="$B" NOXCH_REMOTE="$REM" NOXCH_POLL=30 RCLONE_CONFIG="$CFG" nohup python3 -B "$B/nox_drive_channel.py" run >"$B/channel.log" 2>"$B/channel.err" &
  fi
  step "6 wait 45s"; sleep 45
  supervisorctl status nox_drive_channel 2>&1 | head -2
  NOXCH_BASE="$B" python3 "$B/nox_drive_channel.py" status 2>&1 | head -5
  RC lsf "${REM}OUT/" | head; 
  RC lsf "${REM}OUT/" | grep -q '^hb.json' && STATE="$STATE HB_OK" || STATE="$STATE NO_HB"
else
  echo "SKIP service install (drive checks failed)"
fi
step "7 report"
{
  echo "mega-drive report $(date -u +%FT%TZ) sha=$SHA state:$STATE"
  df -h /workspace | tail -1
  nvidia-smi --query-gpu=name,memory.used,memory.total --format=csv,noheader 2>&1
  tail -n 40 "$LOG"
  echo "--- channel.err"; tail -n 20 "$B/channel.err" 2>/dev/null
} > "$S/mega_report.txt"
RC copyto "$S/mega_report.txt" "${REM}OUT/mega_report.txt"; echo "report upload rc=$?"
echo "RESULT:$STATE"
