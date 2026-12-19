#!/bin/bash
N=/workspace/nox; D=$N/state/k1x_dl
echo "== tools"; for t in cmake nvcc gcc g++ ninja git ccache make; do echo -n "$t: "; (command -v $t || ls /usr/local/cuda*/bin/$t 2>/dev/null|head -1) | head -1; done; ls -d /usr/local/cuda* 2>/dev/null; nproc
echo "== llama ver"; timeout 20 $N/bin/llama-server --version 2>&1 | head -3
echo "== net"; for u in https://github.com https://huggingface.co https://pypi.org https://registry.npmjs.org; do echo -n "$u "; curl -s -m 8 -o /dev/null -w "%{http_code}\n" $u; done
echo "== src dirs"; ls -d $N/src/* $N/build/* $N/llama.cpp* $N/ik_llama* $N/stable-diffusion* 2>/dev/null | head; 
echo "== pip rcpt"; cat $D/pip_receipts.tsv 2>&1 | cut -c1-170; ls $D
echo "== npm"; wc -l $D/npm_receipts.tsv; ls $N/pkg_web/*.tgz 2>/dev/null | wc -l; tail -3 $D/npm_run.log
echo "== small models"; find $N/models -maxdepth 3 -name "*.gguf" -size -1500M 2>/dev/null | head -5
echo "== load"; uptime; free -g | sed -n 2p; nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total,temperature.gpu --format=csv,noheader
echo "== disk"; df -h $N | tail -1
