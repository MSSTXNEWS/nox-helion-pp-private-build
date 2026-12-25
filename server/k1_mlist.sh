cd /workspace/nox/models
du -x -d2 -m . 2>/dev/null | sort -k2 | awk '{printf "%s\t%s\n",$1,$2}'
echo ---GGUF; find . -type f -size +300M \( -name '*.gguf' -o -name '*.safetensors' -o -name '*.bin' \) -printf '%s %p\n' 2>/dev/null | awk '{printf "%dM %s\n",$1/1048576,$2}' | sort -k2 | head -150
echo ---SWAP; grep -E 'model:|-m |\.gguf' /workspace/nox/swap/nox_v10_heavy.yaml 2>/dev/null | grep -oE '/workspace[^ "]*\.gguf' | sort -u
