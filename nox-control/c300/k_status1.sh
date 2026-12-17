echo "C300: k_status1 (read-only)"
date -u; hostname; uptime
nvidia-smi -L 2>&1 | head -4
nvidia-smi --query-gpu=name,memory.used,memory.total,temperature.gpu --format=csv,noheader 2>&1 | head -4
df -h /workspace | tail -1
supervisorctl status 2>&1 | head -40
ls -la /run/nox/STOP /workspace/nox/STOP /var/lib/nox-channel-v1/requests 2>&1 | head -8
curl -s -m5 http://127.0.0.1:8091/health | head -c 300; echo
ps aux | grep -Ei "llama-server|vllm" | grep -v grep | cut -c1-200 | head -5
