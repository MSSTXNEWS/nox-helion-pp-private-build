#!/usr/bin/env bash
# NOX HELION v13.7 — existing DL100 model recovery, SHA-exact duplicate cleanup.
# No new owner/queue/scheduler, no GPU inference, no unique-weight deletion.
# Native worker checks STOP throughout the transfer and terminates loader group.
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
pin deploy/nox_v137_dl100_guarded_launch.py 7b38963a3830db82897dcc1105e871c85728d57d
pin deploy/nox_dl100_launch.sh 978240dda4948fe026b143f38b433ebf460c1763
pin deploy/nox_dl100_exact_clean.py 44dd46da17a1d1c35f4a27f04a9b978332d4bcb1
pin deploy/nox_dl100_worker_v12.py 5a359aefc35e1b3fd4cf25691636c9c6139fa676
pin deploy/nox_k1_megafast_census_v12.py 64f8a4af0849477a215b064edaca4dd02d936253
pin deploy/load_all_models.sh 5a8efbc9bf553770b180728bf92ee7a6539e3dc3
pin deploy/load_all_models.py 40fdea5678f154dea4cd13379e6f2308ecb1b566
pin deploy/model_map.json f45b6bed31d3008762f4539ae68acc06b62f465f
for mark in STOP STOP_ALL stop.active stop_global NOX_STOP owner_stop.active; do
    [[ ! -e "$STATE/$mark" && ! -L "$STATE/$mark" ]] || {
        echo "HOLD_STOP:$mark"; exit 75;
    }
done
timeout -k 3s 30s python3 -I -B "$R/deploy/nox_dl100_worker_v12.py" --selftest
echo "NOX_V137_MODEL_RECOVERY: incumbent DL100 exact cleanup + adaptive staging, background final receipt required"
timeout -k 8s 315s python3 -I -B "$R/deploy/nox_v137_dl100_guarded_launch.py" --apply
echo "NOX_V137_DISPATCHED_NOT_ATTESTED: read /workspace/nox/control_reports/NOX_V137_DL100_GUARDED.json and nox_dl100_final.json"
