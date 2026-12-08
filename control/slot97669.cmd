#!/usr/bin/env bash
# Superseded: legacy 44-COLD-ID deletion is incompatible with active 35-COLD policy.
# Deliberately no-op: never execute deploy/nox_cold_evict_v1.py on K1.
# Use the exact source-pinned v13.8 cold lifecycle through OneMind v2 slot97677.
set -Eeuo pipefail
echo NOX_LEGACY_COLD44_DISABLED_NO_DELETE
echo NOX_COLD35_OWNER_POLICY_IS_CANONICAL
exit 0
