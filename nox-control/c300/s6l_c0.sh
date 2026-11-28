echo "K1: s6l_c0"
V=/workspace/nox/state/cvectors; head -c 1500 $V/run_cvgen.sh | cut -c1-200; ls /workspace/nox/models 2>/dev/null | head; pgrep -af llama-server | cut -c1-200 | head -3; nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader
echo END
