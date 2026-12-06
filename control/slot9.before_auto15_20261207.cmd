#!/usr/bin/env bash
# ARCHIVAL ONLY: original slot9 retained below; poller may match this filename.
# Intentionally NO EXECUTION. Current slot9.cmd has already been restored.
: <<'NOX_SLOT9_ARCHIVE_READ_ONLY'
# slot9 (Кодер B): статус вытеснения/докачки (изменить метку для повторного запуска): rev 2
cd /workspace/nox; echo "== slot9 $(date +%F_%T)"; df -h /workspace|tail -1; echo "dl_daemon процессов: $(pgrep -fc dl_daemon.py)"; echo "--вытеснено--"; python3 control_repo/deploy/vacate.py status; echo "--models53--"; python3 control_repo/deploy/studii/models53.py status | head -60; echo "--лог--"; tail -15 agent/out/dl_daemon.log 2>&1

NOX_SLOT9_ARCHIVE_READ_ONLY
