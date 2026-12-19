#!/bin/bash
cd /workspace/nox
for f in /etc/supervisor/conf.d/nox_llama_swap.conf /etc/supervisor/conf.d/nox_svc_swap.conf; do echo "--- $f"; grep -E "^(\[program|command|directory|autostart)" $f | cut -c1-500; done
C=$(grep -o "\-config [^ ]*" /etc/supervisor/conf.d/nox_llama_swap.conf | awk '{print $2}'); echo "cfg=$C"; [ -f "$C" ] && head -c 3500 "$C"
ss -ltnp 2>/dev/null | grep -E "llama-swap|:83" | cut -c1-140
