#!/bin/bash
R=/workspace/nox
echo "== TURN raw"; curl -s -m 60 -X POST http://127.0.0.1:8091/api/turn -H 'Content-Type: application/json' -d '{"conversation_id":"probe_e1","text":"Скажи: готов"}' | head -c 700; echo
echo "== bus dirs"; ls -d $R/state/bus* $R/state/*bus* $R/bus* 2>/dev/null | head; for d in $R/state/bus $R/state/swarm $R/state/swarm/bus603; do [ -d $d ] && { echo "-- $d"; ls -t $d | head -8; echo "files: $(ls $d | wc -l)"; }; done
echo "== bus603 script paths"; grep -oE "/workspace/nox/[A-Za-z0-9_/.-]+" $R/bin/nox_swarm_refill_bus603.py | sort | uniq -c | sort -rn | head -12
echo "== swarm status"; head -c 700 $R/state/swarm/swarm_247_status.json 2>/dev/null; echo; head -c 500 $R/state/swarm/channels_100_status.json 2>/dev/null; echo
