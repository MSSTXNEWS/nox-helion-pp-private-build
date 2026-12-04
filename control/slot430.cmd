# slot430: READ-ONLY зонд для точечного свапа gpt-oss-120b (ничего не меняет/не удаляет)
r=/workspace/nox
echo "== df"; df -BG $r | tail -1
echo "== gpt-oss файлы на диске/shm"
find $r /dev/shm -xdev \( -iname '*gpt-oss*' -o -iname '*gpt_oss*' \) -not -path '*/.git/*' 2>/dev/null | head -40 | while read p; do du -sh -- "$p" 2>/dev/null; done
echo "== models/big/council"; ls -la $r/models/big/council 2>&1 | head -30
echo "== HF-кэш gpt-oss"; find / -xdev -maxdepth 7 -iname '*gpt-oss-120b*' -not -path '/proc/*' 2>/dev/null | head -10
echo "== sha/манифесты упоминающие 120b"; grep -rIl 'gpt-oss-120b' $r/state $r/control_repo/state 2>/dev/null | head -10
echo "== в конфигах запуска (llama-swap, env, supervisor)"; grep -rIn 'gpt-oss' $r/state/*.env $r/state/*.yaml $r/state/*.yml $r/state/*.json /etc/supervisor* $r/llama-swap* $r/config* 2>/dev/null | cut -c1-220 | head -20
echo "== процессы llama/gpt-oss"; ps -eo pid,rss,args | grep -E '[l]lama|[g]pt-oss|[l]lama-swap' | cut -c1-260 | head -30
echo "== открыто 120b?"; (command -v lsof >/dev/null && lsof 2>/dev/null | grep -i 'gpt-oss-120b' | head -5) || echo "lsof нет/не открыт"
echo "== nvidia-smi"; nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader 2>&1; nvidia-smi --query-compute-apps=pid,used_memory --format=csv,noheader 2>&1 | head -20
echo "== free/cgroup"; free -g | head -2; cat /sys/fs/cgroup/memory.current /sys/fs/cgroup/memory.max 2>/dev/null
echo "== zram/swap"; (zramctl 2>&1 | head -3); swapon --show 2>&1 | head -4
echo "== llama-server версия/флаги"; for b in $(command -v llama-server) $r/bin/llama-server $r/llama.cpp/build/bin/llama-server; do [ -x "$b" ] && { echo $b; timeout 10 $b --version 2>&1 | head -3; timeout 10 $b --help 2>&1 | grep -E -- '-ctk|--cache-reuse|-fa,|flash-attn' | head -6; break; }; done
echo "== скачивание: aria2/hf_transfer"; command -v aria2c; python3 -c 'import hf_transfer;print("hf_transfer ok")' 2>&1 | tail -1
echo "== nox_compute.env"; cat $r/state/nox_compute.env 2>&1 | head -30
echo "== лоадер потоки"; grep -n -i 'workers\|max_workers\|NOX_DL' $r/control_repo/deploy/load_all_models.py 2>/dev/null | head -15
