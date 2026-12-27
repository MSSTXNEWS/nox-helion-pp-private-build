# read-only: services and GPU memory
supervisorctl status 2>&1 | cut -c1-110
echo ---GPU; nvidia-smi --query-gpu=memory.used,memory.total,utilization.gpu --format=csv,noheader
echo ---PROC; ps -eo etime,rss,comm --sort=-rss | head -8
