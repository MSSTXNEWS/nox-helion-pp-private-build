#!/usr/bin/env bash
# NOX K1 one-shot COLD weight eviction; no backup and no parallel cleaner.
set -Eeuo pipefail
umask 077
R=/workspace/nox/control_repo
STATE=/workspace/nox/state
[[ -d "$R/.git" && -d "$STATE" && -d /workspace/nox/control_reports ]] || { echo HOLD_NATIVE_K1_ROOT; exit 75; }
[[ "$(git -C "$R" symbolic-ref --quiet --short HEAD)" == ops-activate ]] || { echo HOLD_BRANCH; exit 75; }
p=deploy/nox_cold_evict_v1.py
expected=f5d1a5ab1cc18f553af4cdfcb780f52e4623ef68
[[ -f "$R/$p" && ! -L "$R/$p" ]] || { echo HOLD_MISSING_SOURCE; exit 75; }
[[ "$(git -C "$R" rev-parse --verify "HEAD:$p")" == "$expected" ]] || { echo HOLD_SOURCE_PIN; exit 75; }
[[ "$(git -C "$R" hash-object --no-filters "$R/$p")" == "$expected" ]] || { echo HOLD_WORKTREE_PIN; exit 75; }
for n in STOP STOP_ALL stop.active stop_global NOX_STOP owner_stop.active; do
 [[ ! -e "$STATE/$n" && ! -L "$STATE/$n" ]] || { echo "HOLD_STOP:$n"; exit 75; }
done
python3 -I -B - "$R/$p" <<'PY'
import ast,sys
with open(sys.argv[1],'r',encoding='utf-8') as f: ast.parse(f.read())
PY
echo 'NOX_COLD_EVICT: attempting strictly-gated local deletion; NO_BACKUP'
exec timeout -k 8s 835s python3 -I -B "$R/$p" --apply
