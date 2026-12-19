#!/bin/bash
N=/workspace/nox
echo "== canon-v6"; cat $N/config/llama-swap-canon-v6.yaml
echo "== candidates"; ls -la $N/config | grep -i -E "swap|cand" | cut -c1-120
echo "== cand v27"; cat $N/config/llama-swap-v27-incoming.candidate.yaml 2>/dev/null | head -40
echo "== role think"; cat $N/swap/nox_role_think.yaml
echo "== swap api"; curl -s -m 5 http://127.0.0.1:8290/v1/models | head -c 600; echo; curl -s -m 5 http://127.0.0.1:8290/running | head -c 300
echo "== llama-swap ver"; $N/bin/llama-swap_284/llama-swap -version 2>&1 | head -2
echo "== registry entry sample"; python3 -c "
import json;d=json.load(open('$N/features/REGISTRY.json'));print(list(d));e=d['entries'];print(len(e));print(json.dumps(e[-1])[:500]);print([x['name'] for x in e])"
echo "== sleep daemon"; supervisorctl status | grep -iE "sleep|swarm|autopilot"; ls $N/organs | head -30
