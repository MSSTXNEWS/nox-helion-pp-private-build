#!/usr/bin/env bash
# NOX HELION v13.8 ONE MEGAPRINT — single incumbent K1 control-poller slot.
# OWNER policy: hot RAM, warm disk, cold remote on demand; no cold copies.
# Unique state: encrypted one current on owner's PC + one current K1 disk,
# both independent SHA verified; reserve 12 GiB free disk.
# No owner/queue duplicate, no blind history replay, no STOP bypass, no fake PASS.
set -Eeuo pipefail
umask 077
export GIT_TERMINAL_PROMPT=0
R=/workspace/nox/control_repo
STATE=/workspace/nox/state
[[ -d "$R/.git" && -d "$STATE" && -d /workspace/nox/control_reports ]] || { echo HOLD_K1_NATIVE_ROOT; exit 75; }
[[ "$(git -C "$R" symbolic-ref --quiet --short HEAD)" == "ops-activate" ]] || { echo HOLD_CONTROL_BRANCH; exit 75; }
pin() {
  local rel="$1" blob="$2"
  [[ -f "$R/$rel" && ! -L "$R/$rel" ]] || { echo "HOLD_FILE:$rel"; exit 75; }
  [[ "$(git -C "$R" rev-parse --verify "HEAD:$rel")" == "$blob" ]] || { echo "HOLD_HEAD:$rel"; exit 75; }
  [[ "$(git -C "$R" hash-object --no-filters "$R/$rel")" == "$blob" ]] || { echo "HOLD_DIRTY:$rel"; exit 75; }
}
pin deploy/nox_v138_megaprint.py 360a776d3a803e87fc14f1b30d2ddefce3e660e4
pin deploy/nox_v138_weight_tiers.json 701791a8856182b38c27cdaae9d89110bbd4dc0e
pin deploy/nox_v138_cold_weight_lifecycle.py 781735ffd5ddb1beb0551461019b2681fdecf154
pin deploy/nox_v138_unique_backup_pc_disk.py 753d435d041aa511e5d8ed469e0e994a5569b519
pin deploy/nox_v136_auto15_native_24x7.py 18511bb6d3b0f5837a9412da2782e043b9ea5a17
pin deploy/nox_v137_global_readback.py b04d38d75ffd15a4e5ed09004abcc32b81210051
pin deploy/nox_auto15_native_megafleet_v12_8.py 313f798177fdb3c98781ccf0f1487635f52f4282
pin deploy/nox_k1_native_boot_v12.py 57585ac6723bbf652f68a6769ebac64b697660ac
pin deploy/model_map.json f45b6bed31d3008762f4539ae68acc06b62f465f
for mark in STOP STOP_ALL stop.active stop_global NOX_STOP owner_stop.active; do
  [[ ! -e "$STATE/$mark" && ! -L "$STATE/$mark" ]] || { echo "HOLD_STOP:$mark"; exit 75; }
done
python3 -I -B "$R/deploy/nox_v138_cold_weight_lifecycle.py" --selftest
python3 -I -B "$R/deploy/nox_v138_unique_backup_pc_disk.py" --selftest
python3 -I -B "$R/deploy/nox_v138_megaprint.py" --selftest
echo "NOX_V138: one native MEGAPRINT, detached launch != K1 acceptance; check native receipts"
timeout -k 5s 45s python3 -I -B "$R/deploy/nox_v138_megaprint.py" --launch
