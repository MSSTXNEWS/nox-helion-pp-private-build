#!/bin/bash
S=/workspace/nox/imgsvc/flux2_canonical.py
cd /workspace/nox
timeout 30 /workspace/nox/venv/bin/python -I $S readiness 2>&1 | head -c 800; echo
grep -n -E "def |prompt|width|height|steps|'model'|onejob|seed" $S | sed -n 1,80p | cut -c1-190
ls -la /workspace/nox/images | tail -4
nvidia-smi --query-gpu=memory.used --format=csv,noheader; df -BG /workspace | tail -1
