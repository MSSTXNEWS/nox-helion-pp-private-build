#!/bin/bash
C=$(grep -l 'program:nox_stt_v1' /etc/supervisor/conf.d/*.conf | head -1); grep -E '^(command|directory)=' $C | cut -c1-200
S=$(grep -E '^command=' $C | grep -o -E '/[^ ]+\.py' | head -1); echo "stt src=$S"
[ -f "$S" ] && grep -n -i -E "transcribe|multipart|'file'|\"file\"|'audio'|\"audio\"|filename|files\[|get_body|content-type" $S | head -20 | cut -c1-180
for p in nox_swarm_100ch nox_swarm_247 nox_autopilot nox_web_server; do f=$(grep -A12 "program:$p\]" /etc/supervisor/conf.d/*.conf | grep -E 'stdout_logfile=|stderr_logfile=' | head -1 | sed 's/.*logfile=//'); echo "-- $p $f"; [ -f "$f" ] && tail -n 6 $f | cut -c1-190; done
echo "-- 8200 per-model route check (no load):"; curl -s -m4 -o /dev/null -w '8200/health=%{http_code} ' http://127.0.0.1:8200/health; curl -s -m4 -o /dev/null -w '8200/v1/models=%{http_code}\n' http://127.0.0.1:8200/v1/models
ps -eo pid,etimes,cmd | grep -E 'llama-server|llama-swap' | grep -v grep | cut -c1-170 | head -8
