#!/bin/bash
cd /workspace/nox
timeout 20 /workspace/nox/bin/llama-server --host 127.0.0.1 --port 18116 --alias nox-tr -m /workspace/nox/models/cascade17/TRANSLATOR/Hy-MT3-7B-Q8_0.gguf -ngl 0 -c 4096 --parallel 1 -fa on -ctk q8_0 -ctv q8_0 -t 4 --jinja --load-mode mmap 2>&1 | grep -v "^$" | tail -12 | cut -c1-250
free -g | sed -n 2p
