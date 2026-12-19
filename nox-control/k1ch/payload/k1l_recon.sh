#!/bin/bash
N=/workspace/nox; D=$N/state/k1x_build
echo "== disk"; df -BG $N | tail -1; free -g | sed -n 2p; nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader
echo "== models dirs"; ls $N/models | head -60; du -sm $N/models/* 2>/dev/null | sort -rn | head -25
echo "== incoming"; ls -la $N/models/_k1x_incoming $N/models/_k1x_incoming2 2>/dev/null | cut -c1-150
echo "== find L-targets"; find $N/models -maxdepth 3 -iname '*qwen3*embed*' -o -maxdepth 3 -iname '*rerank*' -o -maxdepth 3 -iname '*qwen3-vl*' -o -maxdepth 3 -iname '*sam2*' -o -maxdepth 3 -iname '*esrgan*' -o -maxdepth 3 -iname '*qwen-image*' -o -maxdepth 3 -iname '*ace*step*' -o -maxdepth 3 -iname '*demucs*' -o -maxdepth 3 -iname '*paddle*' 2>/dev/null | head -30
echo "== build status"; for f in $D/*.status $D/*.commit; do echo "$f: $(cat $f)"; done 2>/dev/null; ls $N/build_k1x/*/build/bin 2>/dev/null | head -30
echo "== ik log"; grep -nE "CMake Error|error:|Error" $D/ik_llama.cpp.log | head -8 | cut -c1-250; tail -5 $D/ik_llama.cpp.log | cut -c1-200
echo "== swap"; ls $N/swap* 2>/dev/null | head; ls $N/state/swap* 2>/dev/null | head
echo "== registry"; ls -la $N/features/REGISTRY.json; python3 -c "import json;d=json.load(open('$N/features/REGISTRY.json'));print(type(d).__name__,len(d)); x=d if isinstance(d,list) else d.get('features',d); print(str(x)[:400])"
echo "== venv"; ls $N/ | head -40
echo "== hf reach"; curl -sI -m 10 https://huggingface.co | head -1
