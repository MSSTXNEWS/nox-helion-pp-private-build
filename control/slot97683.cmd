#!/usr/bin/env bash
# NOX HELION: SuperCode-only v12.13 canonical binary registry, STAGE ONLY.
# Existing poller delivers a SHA-pinned command. No OwnerPort/queue/COMBANK/S03
# modification, no service restart, no weight download or text bus activation.
set -Eeuo pipefail
umask 077
export GIT_TERMINAL_PROMPT=0
ROOT=/workspace/nox
REPO="$ROOT/control_repo"
SCRIPT=deploy/nox_supercode_binary_v12_13.py
SCRIPT_SHA=ea4ae51ffad1dbc445e390d9ca03a4eb6ee10fc4
POLICY=deploy/nox_supercode_only_v12_13.json
POLICY_SHA=79de5e8a3b913a45f9a970ea5e84cc4820b6eff5
REGISTRY=deploy/nox_supercode_v12_contract.json
REGISTRY_SHA=d8c0dce6d8be7173b8767b00b2b96c66a392f725
for folder in "$ROOT" "$ROOT/state" "$REPO/.git"; do
  [[ -d "$folder" && ! -L "$folder" ]] || { echo HOLD_K1_ROOT; exit 75; }
done
[[ "$EUID" -eq 0 ]] || { echo HOLD_TRUSTED_K1_ROOT; exit 75; }
[[ "$(git -C "$REPO" symbolic-ref --quiet --short HEAD)" == ops-activate ]] || { echo HOLD_BRANCH; exit 75; }
verify_source() {
  local rel="$1" sha="$2"
  [[ -f "$REPO/$rel" && ! -L "$REPO/$rel" ]] || { echo HOLD_SOURCE_FILE; exit 75; }
  [[ "$(git -C "$REPO" rev-parse --verify "HEAD:$rel")" == "$sha" ]] || { echo HOLD_GIT_BLOB; exit 75; }
  [[ "$(git -C "$REPO" hash-object --no-filters "$REPO/$rel")" == "$sha" ]] || { echo HOLD_WORKTREE_BLOB; exit 75; }
}
verify_source "$SCRIPT" "$SCRIPT_SHA"
verify_source "$POLICY" "$POLICY_SHA"
verify_source "$REGISTRY" "$REGISTRY_SHA"
timeout -k 5s 45s python3 -I -B "$REPO/$SCRIPT" --selftest
timeout -k 5s 90s python3 -I -B "$REPO/$SCRIPT" --audit
set +e
timeout -k 5s 90s python3 -I -B "$REPO/$SCRIPT" --compile
RC=$?
set -e
echo "NOX_SUPERCODE_CANONICAL_COMPILE_EXIT=$RC"
echo "NOX_SUPERCODE_COMPILED_BINARY=$ROOT/state/nox_supercode_v12_13/registry.nxb"
if [[ "$RC" -eq 0 ]]; then
 echo NOX_SUPERCODE_BINARY_STAGED_NOT_ACTIVATED_NO_AUTO15_PASS
 exit 0
fi
echo HOLD_NATIVE_BINARY_REGISTRY_COMPILE_NO_BLIND_REPLAY
exit 75
