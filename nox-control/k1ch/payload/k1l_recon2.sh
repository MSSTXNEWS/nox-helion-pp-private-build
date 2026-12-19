#!/bin/bash
N=/workspace/nox; D=$N/state/k1x_build
echo "== L-target sizes"; for d in memory vision spec emotion audio mx judge voice; do echo "-- $d"; find $N/models/$d -maxdepth 2 -type f -size +1M -printf '%s %p\n' 2>/dev/null | sort -rn | head -12 | awk '{printf "%dMB %s\n",$1/1048576,$2}'; done
echo "== ik cmake err"; sed -n 40,70p $D/ik_llama.cpp.log | cut -c1-200
echo "== sd cmake err"; grep -nB2 -A8 "CMake Error" $D/sd.cpp.log | head -30 | cut -c1-200
echo "== nvcc/cmake"; which nvcc cmake ninja gcc; nvcc --version | tail -2; gcc --version | head -1; ls /usr/local/ | head
echo "== swap main"; grep -nE "^models:|^  [a-z0-9_.-]+:|ttl|cmd" $N/state/swap*/llama-swap.yaml 2>/dev/null | head -50 | cut -c1-200; ls $N/swap* 2>/dev/null | head -3
echo "== ROLES"; python3 -c "import json;d=json.load(open('$N/models/ROLES.json'));print(json.dumps(d)[:1500])"
echo "== hf"; curl -s -m 10 -o /dev/null -w '%{http_code}\n' https://huggingface.co/api/models/Qwen/Qwen3-VL-8B-Instruct
echo "== pip venv_pkg"; ls $N | grep -i venv; $N/venv_pkg/bin/pip list 2>/dev/null | grep -iE "demucs|paddle|lightrag|letta|smolagents|openhands|docling|markitdown|trafilatura|gitleaks|presidio|gliner|opentelemetry|realesrgan|torch " | head -20
echo "== bins"; which restic gitleaks uptime-kuma 2>&1 | head; ls $N/bin $N/state/k1x_build 2>/dev/null | head -30
