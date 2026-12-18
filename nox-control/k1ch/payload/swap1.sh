#!/bin/bash
cd /workspace/nox
echo "== confs"; grep -l "llama-server" /etc/supervisor/conf.d/*.conf
for f in $(grep -l "llama-server" /etc/supervisor/conf.d/*.conf); do echo "--- $f"; grep -E "^(\[program|command|directory|autostart|environment)" $f | cut -c1-900; done
echo "== llama-swap"; ls -la bin | grep -i swap; mkdir -p /workspace/nox/swap
cd /workspace/nox/swap
U=$(curl -s -m 20 https://api.github.com/repos/mostlygeek/llama-swap/releases/latest | grep -o '"browser_download_url": *"[^"]*linux_amd64[^"]*"' | head -3); echo "$U"
