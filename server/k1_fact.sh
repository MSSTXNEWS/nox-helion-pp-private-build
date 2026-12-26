echo "== службы"; supervisorctl status 2>&1 | awk '{print $2}' | sort | uniq -c
echo "== RUNNING"; supervisorctl status 2>&1 | awk '$2=="RUNNING"{print $1}' | tr '\n' ' '; echo
echo "== frozen.list"; ls -l /tmp/nox_frozen.list 2>/dev/null || echo нет
echo "== диск"; df -h /workspace | tail -1; du -sh /workspace/nox/models 2>/dev/null
echo "== gpu"; nvidia-smi --query-gpu=utilization.gpu,memory.used --format=csv,noheader
echo "== llama"; ps -eo comm | grep -c '^llama'
for p in 8091 8104 8126 8190; do echo $p $(curl -s -m3 -o /dev/null -w %{http_code} http://127.0.0.1:$p/health); done
