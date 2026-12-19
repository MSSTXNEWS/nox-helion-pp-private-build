#!/bin/bash
N=/workspace/nox
echo "== df"; df -h $N | tail -1
echo "== health"; for p in 8200 8290 8121 8120; do echo -n "$p "; curl -s -m 5 -o /dev/null -w "%{http_code}\n" http://127.0.0.1:$p/health || echo fail; done
echo "== quarantine"; du -sh $N/_to_delete_20261219/* 2>&1 | head
echo "== sizes"; du -sh $N/models/warm $N/models/nano_lora $N/models/trained_synergy 2>&1
echo "== lsof"; for d in $N/_to_delete_20261219 $N/models/warm $N/models/nano_lora $N/models/trained_synergy; do echo "$d: $(timeout 20 lsof +D $d 2>/dev/null | wc -l)"; done
echo "== conf refs"
grep -nE "trained_synergy|models/warm|nano_lora|nox-warm-ru|synergy39" /etc/supervisor/conf.d/*.conf $N/swap/*.yaml $N/config/*.yaml $N/config/*.json 2>/dev/null | grep -vE "\.bak|pre_|bak" | cut -c1-220 | head -30
echo "== swarm"; grep -n "def \|^HANDLERS\|handler" $N/organs/swarm/safe_handlers.py | head -50
echo "== scaler"; ls $N/subagents 2>&1 | head; 
