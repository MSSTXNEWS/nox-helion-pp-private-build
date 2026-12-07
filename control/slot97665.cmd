#!/usr/bin/env bash
# NOX HELION v13.6: activate EXISTING 15 native-gated AUTO worker processes.
# Supervisor autostart/autorestart=24/7 configuration, not fake task acceptance.
# No model downloads, queue/owner duplication, STOP bypass, disk deletion or reboot.
set -Eeuo pipefail
umask 077
export GIT_TERMINAL_PROMPT=0
R=/workspace/nox/control_repo
STATE=/workspace/nox/state
REP=/workspace/nox/control_reports
[[ -d "$R/.git" && -d "$STATE" && -d "$REP" ]] || { echo HOLD_K1_NATIVE_ROOT; exit 75; }
[[ "$(git -C "$R" symbolic-ref --quiet --short HEAD)" == "ops-activate" ]] || {
    echo HOLD_CONTROL_BRANCH; exit 75;
}
pin() {
    local rel="$1" blob="$2"
    [[ -f "$R/$rel" && ! -L "$R/$rel" ]] || { echo "HOLD_FILE:$rel"; exit 75; }
    [[ "$(git -C "$R" rev-parse --verify "HEAD:$rel")" == "$blob" ]] || { echo "HOLD_SOURCE:$rel"; exit 75; }
    [[ "$(git -C "$R" hash-object --no-filters "$R/$rel")" == "$blob" ]] || { echo "HOLD_DIRTY:$rel"; exit 75; }
}
pin deploy/nox_v136_auto15_native_24x7.py 18511bb6d3b0f5837a9412da2782e043b9ea5a17
pin deploy/nox_auto15_native_megafleet_v12_8.py 313f798177fdb3c98781ccf0f1487635f52f4282
for mark in STOP STOP_ALL stop.active stop_global NOX_STOP owner_stop.active; do
    [[ ! -e "$STATE/$mark" && ! -L "$STATE/$mark" ]] || {
        echo "HOLD_STOP:$mark"; exit 75;
    }
done
timeout -k 3s 30s python3 -I -B "$R/deploy/nox_v136_auto15_native_24x7.py" --selftest
echo "NOX_V136_AUTO15_NATIVE_24X7: supervised physical worker activation attempt (NOT COMBANK)"
exec timeout -k 8s 840s python3 -I -B "$R/deploy/nox_v136_auto15_native_24x7.py" --install
