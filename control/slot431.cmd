# slot431: READ-ONLY, короткий зонд (диск/120b/council/ресурсы), без изменений
r=/workspace/nox
echo "DF: $(df -BG $r | tail -1)"
echo "COUNCIL_DIR:"; ls -la $r/models/big/council 2>&1 | head -20
echo "COUNCIL_DU:"; du -sh $r/models/big/council/* 2>/dev/null | head -20
echo "FIND120:"; find $r/models /dev/shm -maxdepth 6 -iname '*gpt-oss-120b*' 2>/dev/null | head -10
echo "FIND20:"; find $r/models /dev/shm -maxdepth 6 -iname '*gpt-oss-20b*' 2>/dev/null | head -10
echo "SWAPYAML:"; grep -n -i -B1 -A6 'gpt-oss\|council' $r/serve/llama-swap.yaml 2>/dev/null | cut -c1-200 | head -40
echo "SWAPMODELS:"; grep -n '^  [a-zA-Z0-9_.:-]*:$' $r/serve/llama-swap.yaml 2>/dev/null | head -40
echo "LSOF120:"; lsof 2>/dev/null | grep -ci 'gpt-oss-120b'
echo "TOPDIRS:"; du -s --block-size=1G $r/models/* 2>/dev/null | sort -rn | head -10
echo "BIG_TOP:"; du -s --block-size=1G $r/models/big/* 2>/dev/null | sort -rn | head -12
echo "GPU:"; nvidia-smi --query-gpu=memory.used,memory.total,temperature.gpu --format=csv,noheader
echo "CPU:"; nproc; lscpu | grep -E 'Model name|Socket|NUMA node\(s\)' | head -3
echo "ZRAM_MOD:"; modprobe -n zram 2>&1 | head -1; ls /sys/block | grep -c zram
