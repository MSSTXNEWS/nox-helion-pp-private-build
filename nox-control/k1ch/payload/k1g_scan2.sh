#!/bin/bash
tail -6 /workspace/nox/state/k1g/comfy_install.log | cut -c1-200
ls -laR /workspace/nox/models/flux/qwen-image-edit 2>&1 | head -20 | cut -c1-140
find /workspace/nox/models -maxdepth 5 -iname '*vae*' 2>/dev/null | head -10
sed -n 1,40p /workspace/nox/imgsvc/flux2_canonical.py | cut -c1-160
ls /workspace/nox/ComfyUI/custom_nodes; df -BG /workspace | tail -1
ps aux | grep -E 'pip|hf|curl|git ' | grep -v grep | head -5 | cut -c1-150
