#!/bin/bash
N=/workspace/nox
echo "== handlers"; grep -nE "^def |^HANDLERS|^    \"[a-z_]+\": " $N/organs/swarm/safe_handlers.py | head -40 | cut -c1-160
echo "== conf 100ch"; grep -A8 "program:nox_swarm_100ch" /etc/supervisor/conf.d/*.conf | head -14 | cut -c1-250
echo "== conf 247"; grep -A8 "program:nox_swarm_247" /etc/supervisor/conf.d/*.conf | head -12 | cut -c1-250
echo "== 100ch code"; f=$(ls $N/organs/swarm/swarm_100ch*.py $N/organs/swarm/*100ch*.py 2>/dev/null|head -1); echo $f; grep -nE "max_workers|ready_safe_batch|WORKERS|def |fail" $f | head -30 | cut -c1-170
echo "== cards"; wc -l $N/state/proposals/canon_gap/cards.jsonl; head -c 700 $N/state/proposals/canon_gap/cards.jsonl; echo; python3 - <<'PY'
import json,collections
c=collections.Counter(); 
for l in open('/workspace/nox/state/proposals/canon_gap/cards.jsonl'):
    try: d=json.loads(l)
    except: continue
    c[(d.get('handler'),d.get('status'),d.get('kind') or d.get('type'))]+=1
print(c.most_common(12))
PY
echo "== done/fail"; ls -la $N/state/swarm* 2>/dev/null | head; ls $N/state/proposals/contracts | head
