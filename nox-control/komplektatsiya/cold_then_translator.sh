#!/usr/bin/env bash
R=https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/claude/k1-status-20261217/nox-control/komplektatsiya; CH=/workspace/nox/channel
exec > $CH/cold_then_translator.log 2>&1
curl -fsSL "$R/purge_cold.sh?t=$(date +%s)" -o $CH/purge_cold.sh && bash $CH/purge_cold.sh
RECOMPLECT_ONLY=TRANSLATOR bash -c "curl -fsSL '$R/run.sh?t=$(date +%s)' | bash -s download"
curl -fsSL "$R/serve_cascade.sh?t=$(date +%s)" -o $CH/serve_cascade.sh && bash $CH/serve_cascade.sh
echo "== done $(date -u +%T)"
