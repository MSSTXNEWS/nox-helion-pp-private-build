#!/bin/bash
# NOX services installer. Default dry-run. --apply installs to $ROOT/services + supervisor confs. Idempotent. --rollback removes confs.
# Boundaries: only /workspace/nox + /etc/supervisor/conf.d/nox_svc_*.conf. Never creates STOP. Never touches nox_drive_channel/nox_control_poll.
set -u
MODE=dry; [ "${1:-}" = "--apply" ] && MODE=apply; [ "${1:-}" = "--rollback" ] && MODE=rollback
SRC=$(cd "$(dirname "$0")" && pwd); ROOT=${NOX_ROOT:-/workspace/nox}; DST=$ROOT/services; PY=${PY:-python3}
SERVICES="selfheal advisor_scan selfimprove life swap absorb bus"
say(){ echo "[bootstrap:$MODE] $*"; }
[ -e "$ROOT/channel/STOP" ] && { say "STOP present - nothing done"; exit 0; }
FREE=$(df -BG --output=avail "$ROOT" | tail -1 | tr -dc 0-9); [ "${FREE:-0}" -ge 22 ] || { say "disk <22G"; exit 1; }
if [ $MODE = rollback ]; then
  for s in $SERVICES; do supervisorctl stop nox_svc_$s 2>/dev/null; rm -f /etc/supervisor/conf.d/nox_svc_$s.conf; done
  supervisorctl reread >/dev/null; supervisorctl update >/dev/null; say "rolled back (code kept in $DST)"; exit 0
fi
for s in $SERVICES; do
  CONF=/etc/supervisor/conf.d/nox_svc_$s.conf
  BODY="[program:nox_svc_$s]
command=$PY -m nox_svc.$s
directory=$DST
environment=PYTHONPATH=\"$DST\",NOX_ROOT=\"$ROOT\"
autostart=true
autorestart=true
startretries=10
stopwaitsecs=15
stdout_logfile=$ROOT/logs/nox_svc_$s.log
redirect_stderr=true
stdout_logfile_maxbytes=20MB
stdout_logfile_backups=3"
  say "conf $CONF"; [ $MODE = apply ] && { mkdir -p $ROOT/logs; printf '%s\n' "$BODY" > $CONF; }
done
if [ $MODE = apply ]; then
  mkdir -p $DST; rm -rf $DST/nox_svc.prev; [ -d $DST/nox_svc ] && mv $DST/nox_svc $DST/nox_svc.prev
  cp -r $SRC/nox_svc $DST/nox_svc; cp $SRC/bootstrap.sh $DST/
  (cd $DST && $PY -m py_compile nox_svc/*.py) || { say "compile failed -> restoring"; rm -rf $DST/nox_svc; [ -d $DST/nox_svc.prev ] && mv $DST/nox_svc.prev $DST/nox_svc; exit 1; }
  supervisorctl reread >/dev/null; supervisorctl update >/dev/null
  say "installed. status:"; supervisorctl status | grep nox_svc_
else say "dry-run: would install $SERVICES to $DST (use --apply)"; fi
