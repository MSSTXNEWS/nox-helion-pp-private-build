#!/bin/bash
N=/workspace/nox
echo "== nvcc cmake"; cmake --version | head -1; gcc --version | head -1
echo "== vision dirs"; for d in $N/models/vision/*; do echo "$(basename $d) $(du -sm $d | cut -f1)MB $(ls $d | head -4 | tr '\n' ' ')"; done
echo "== swap files"; ls $N/swap* -d; ls $N/state/swap* 2>/dev/null | head; grep -rl "ttl" $N/swap* 2>/dev/null | head
echo "== llama-swap.yaml (head)"; f=$(ls $N/state/swap*/llama-swap.yaml $N/swap/llama-swap.yaml 2>/dev/null | head -1); echo $f; head -c 1800 $f
echo "== roles"; python3 -c "import json;d=json.load(open('$N/models/ROLES.json'));print(list(d)[:40] if isinstance(d,dict) else len(d))"
echo "== pip"; $N/venv_pkg/bin/pip list 2>/dev/null | grep -iE "^(demucs|paddle|lightrag|letta|smolagents|openhands|docling|markitdown|trafilatura|presidio|gliner|opentelemetry-sdk|realesrgan|torch|huggingface)" | head
echo "== bins"; which restic gitleaks node; ls $N/bin | head -20; ls $N/models/flux $N/models/vision/sam2.1-hiera-tiny
echo "== hf"; curl -s -m 10 -o /dev/null -w '%{http_code}\n' https://huggingface.co/api/models/Qwen/Qwen3-VL-8B-Instruct
