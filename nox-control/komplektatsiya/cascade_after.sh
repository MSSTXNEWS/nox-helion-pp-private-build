#!/usr/bin/env bash
# Порядок: остановить свои серверы s0/a1/a2 -> purge synergy37 (слово владельца) -> загрузка TRANSLATOR (параллельно) -> serve_cascade (S0 в GPU).
R=https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/claude/k1-status-20261217/nox-control/komplektatsiya; CH=/workspace/nox/channel
exec > $CH/cascade_after.log 2>&1
echo "== $(date -u +%T) cascade_after"
for r in s0 a1 a2; do pkill -f "[a]lias nox-$r"; done; sleep 4
curl -fsSL "$R/purge_synergy37.sh?t=$(date +%s)" -o $CH/purge_synergy37.sh && bash $CH/purge_synergy37.sh
echo "== $(date -u +%T) purge done"
(RECOMPLECT_ONLY=TRANSLATOR bash -c "curl -fsSL '$R/run.sh?t=$(date +%s)' | bash -s download" > $CH/recomplect_translator.log 2>&1 &)
curl -fsSL "$R/serve_cascade.sh?t=$(date +%s)" -o $CH/serve_cascade.sh && bash $CH/serve_cascade.sh
echo "== $(date -u +%T) serve done"
