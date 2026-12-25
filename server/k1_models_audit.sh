cd /workspace/nox
echo "== gguf on disk (size_GB path)"
find /workspace/nox /dev/shm -name '*.gguf' -size +50M -printf '%s %p\n' 2>/dev/null | sort -k2 | awk '{printf "%.1f %s\n",$1/1073741824,$2}' | head -80
echo "== live 8190"; curl -s -m 5 127.0.0.1:8190/v1/models | python3 -c 'import sys,json;print([m["id"] for m in json.load(sys.stdin)["data"]])' 2>&1 | head -c 600
echo "== live 8104/8129"; for p in 8104 8129 8122; do echo $p; curl -s -m 5 127.0.0.1:$p/v1/models | head -c 250; echo; done
echo "== swap cfg models"; grep -E '^\s{2}"?[a-z0-9_]+"?:\s*$|\.gguf' swap/nox_v10_heavy.yaml 2>/dev/null | head -60
echo "== df/gpu"; df -h /workspace | tail -1; nvidia-smi --query-gpu=memory.used,memory.total,utilization.gpu,temperature.gpu --format=csv,noheader
echo "== svc"; supervisorctl status 2>&1 | grep -v RUNNING | head
