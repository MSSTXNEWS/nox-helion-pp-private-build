#!/usr/bin/env bash
# NOX K1 15-AUTO request through existing watched slot9 (slots 1..10).
# Runs safe pinned source stage; will not bypass canonical owner/CAS/STOP.
ROOT=/workspace/nox
SCRIPT="$ROOT/control_repo/control/slot512.cmd"
if [[ -f "$SCRIPT" && ! -L "$SCRIPT" ]]; then
    bash "$SCRIPT" 2>&1
    RC=$?
    echo "NOX15_SLOT512_EXIT=$RC"
else
    echo "NOX15_SLOT512=HOLD_CONTROL_CHECKOUT_SCRIPT_MISSING"
fi
# Retain the prior slot9 read-only status check.
cd /workspace/nox || exit 0
echo "== slot9 legacy status $(date +%F_%T) =="
df -h /workspace | tail -1
echo "download daemon processes: $(pgrep -fc dl_daemon.py)"
python3 control_repo/deploy/vacate.py status 2>&1 | head -12
python3 control_repo/deploy/studii/models53.py status 2>&1 | head -30
tail -15 agent/out/dl_daemon.log 2>&1
