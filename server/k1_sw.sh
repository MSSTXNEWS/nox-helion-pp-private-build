# read-only: cascade swap service state and recent log lines (long strings masked)
supervisorctl status nox_cascade_swap nox_web_server 2>&1 | cut -c1-110
for f in /var/log/supervisor/*cascade_swap*; do [ -f "$f" ] && { echo "== $f"; tail -n 14 "$f" | cut -c1-170 | sed -E 's/[A-Za-z0-9_\-]{32,}/***/g'; }; done
echo ---GPU; nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader
ps -eo etime,rss,comm | grep -i llama | head -5
