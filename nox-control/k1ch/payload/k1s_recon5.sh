#!/bin/bash
N=/workspace/nox
echo "== lock holder"; L=$(find $N/state -name fast_backends.lock 2>/dev/null | head -3); echo "$L"; for f in $L; do (fuser -v $f 2>&1; lsof $f 2>&1 | head -5) | cut -c1-200; done
for p in $(for f in $L; do fuser $f 2>/dev/null; done | tr ' ' '\n' | sort -u); do ps -o pid,etimes,args -p $p | cut -c1-200; done
ps -eo pid,etimes,args | grep -E "nox_manager|manager_loop|fast_backend" | grep -v grep | cut -c1-200
echo "== batch"; B=$N/state/proposals/contracts/ready_safe_batch.jsonl
python3 - <<'P'
import json,collections
B="/workspace/nox/state/proposals/contracts/ready_safe_batch.jsonl"
c=collections.Counter();h=collections.Counter();k=None
for l in open(B):
    try:d=json.loads(l)
    except: c['bad']+=1;continue
    c[d.get('status')]+=1;h[d.get('handler')]+=1;k=k or list(d)
print(dict(c));print(dict(h));print(k)
P
echo "== fabric"; F=$N/organs/swarm/swarm_100ch_fabric.py; wc -l $F; grep -n "done_total\|ok.*True\|def \|template\|stub\|заглуш" $F | cut -c1-170 | head -70
echo "== 247"; ls $N/organs/swarm | head -30; ls $N/state/swarm | head -20
