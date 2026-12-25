# owner-run. Удаляет ТОЛЬКО докачки каталога и кэши; веса в models, код, venv, службы не трогает.
set -u
N=/workspace/nox
echo before; df -h /workspace | tail -1
pkill -f k1_dl_catalog.py 2>/dev/null
rm -rf -- $N/staging/catalog_dl
rm -rf -- /workspace/.hf_home/hub/.locks /root/.cache/pip /root/.cache/huggingface 2>/dev/null
find /tmp /var/tmp -mindepth 1 -mtime +1 -delete 2>/dev/null
find /var/log -type f -name '*.gz' -delete 2>/dev/null
find /var/log -type f -size +50M -exec truncate -s 0 {} \; 2>/dev/null
echo after; df -h /workspace | tail -1
