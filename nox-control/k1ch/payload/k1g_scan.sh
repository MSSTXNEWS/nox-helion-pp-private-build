#!/bin/bash
tail -8 /workspace/nox/state/k1g/comfy_install.log | cut -c1-200
ls /workspace/nox/imgsvc /workspace/nox/forge /workspace/nox/forge_gen 2>&1 | head -30
find /workspace/nox/models /workspace/nox/forge /workspace/nox/imgsvc -maxdepth 4 \( -name '*.safetensors' -o -name '*.gguf' -o -name '*.ckpt' \) -size +500M 2>/dev/null | grep -i -E 'sd|xl|turbo|flux|diffus|unet|checkpoint|lcm|lightning|dream|juggern|realvis' | head -20
ls -la /etc/supervisor/conf.d | head -60 | awk '{print $9}' | tr '\n' ' '
echo; grep -l -i -E 'atelier|8500|imgsvc' /etc/supervisor/conf.d/* 2>/dev/null
grep -n -E '8500|graphics' /workspace/nox/web/pkg/server/service_routes_v7.py | head -10 | cut -c1-200
md5sum /workspace/nox/web/pkg/server/web_server.py; grep -n -c graphics /workspace/nox/web/pkg/server/web_server.py
