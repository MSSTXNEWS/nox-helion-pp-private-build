#!/bin/bash
N=/workspace/nox
echo "## SWAPYAML"; ls $N/swap/*.yaml $N/config/llama-swap*.yaml 2>/dev/null | head -12
for y in $N/swap/nox_cascade*.yaml $N/config/llama-swap-v27*.yaml; do [ -f $y ] && { echo "-- $y"; grep -E '^  [a-zA-Z0-9_.-]+:$' $y | tr -d ' :' | tr '\n' ' '; echo; }; done 2>/dev/null | head -c 1500
echo "## CASCADE keywords"; grep -l -i -E 'inkling|t-pro|nemotron|bolt|hy-mt|flint|qwen3guard|t-search' $N/swap/*.yaml $N/config/*.yaml 2>/dev/null | head -8
grep -h -i -o -E 'Inkling[^ "]*|T-pro[^ "]*|Nemotron[^ "]*|Hy-MT[^ "]*|Flint[^ "]*|Qwen3Guard[^ "]*' $N/swap/*.yaml $N/config/*.yaml 2>/dev/null | sort -u | head -20 | tr '\n' ' '; echo
echo "## CRON"; crontab -l 2>/dev/null | grep -v '^#' | head -8 | cut -c1-140; ls /etc/cron.d 2>/dev/null | head
echo "## SLEEP/SOUL"; supervisorctl status | grep -i -E 'sleep|soul|memfs'; ls $N/state | grep -i -E 'sleep|soul|memfs'; find $N -maxdepth 3 -iname '*soul_memfs*' -not -path '*/node_modules/*' 2>/dev/null | head -4; ls -la --time-style=+%F_%T $N/state/*sleep* 2>/dev/null | head -4
echo "## SUBTITLES handler"; L=$(grep -n 'def _k1v_subtitles' $N/web/pkg/server/web_server.py | cut -d: -f1); sed -n "${L},$((L+28))p" $N/web/pkg/server/web_server.py | cut -c1-180
