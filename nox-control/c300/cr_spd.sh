echo "K1: cr_spd (GPU short benchmark of sd flux flags; numbers only)"; export RUNNER_TRACKING_ID=""
N=/workspace/nox; F=$N/models/flux; T5=$N/models/first/city96/t5-v1_1-xxl-encoder-gguf/t5-v1_1-xxl-encoder-Q8_0.gguf; SD=$N/bin/sd
echo "server_mode_flags=$($SD --help 2>&1 | grep -ciE 'server|serve|daemon|listen') fa_flag=$($SD --help 2>&1 | grep -c -- '--diffusion-fa') vae_tiling=$($SD --help 2>&1 | grep -c -- '--vae-tiling') offload=$($SD --help 2>&1 | grep -c -- '--offload-to-cpu')"
echo "pre vram_free_MiB=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits) chat=$(curl -s -o /dev/null -m 5 -w %{http_code} http://127.0.0.1:8104/health) pagecache_G=$(free -g | awk '/Mem:/{print $6}')"
run(){ tag=$1; shift; s=$(date +%s.%N); $SD --diffusion-model $F/flux1-schnell-q4_0.gguf --vae $F/ae.safetensors --clip_l $F/clip_l.safetensors --t5xxl $T5 -p "a cozy lighthouse on a rock at dusk, oil painting" --cfg-scale 1.0 --sampling-method euler --seed 7 -t 8 -o /tmp/spd_$tag.png "$@" > /tmp/spd_$tag.log 2>&1; rc=$?; e=$(date +%s.%N)
  echo "$tag rc=$rc total_s=$(echo "$e - $s" | bc | cut -c1-5) $(grep -aoE '(sampling completed|generate_image completed|decode_first_stage completed|get_learned_condition completed|loading tensors completed)[^,]*in [0-9.]+s' /tmp/spd_$tag.log | sed -E 's/ completed.*in /=/' | tr '\n' ' ') vram_peak_unknown"; }
nv(){ while :; do nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits >> /tmp/spd_vram.txt; sleep 0.5; done; }
rm -f /tmp/spd_vram.txt; nv & NVP=$!
run base768 --steps 4 -W 768 -H 768
run base768b --steps 4 -W 768 -H 768
run s512 --steps 4 -W 512 -H 512
run s512fa --steps 4 -W 512 -H 512 --diffusion-fa
run s640fa --steps 4 -W 640 -H 640 --diffusion-fa
run s512t5cpu --steps 4 -W 512 -H 512 --diffusion-fa --backend te=cpu
run s512steps2 --steps 2 -W 512 -H 512 --diffusion-fa
kill $NVP 2>/dev/null; echo "vram_used_max_MiB=$(sort -n /tmp/spd_vram.txt | tail -1) chat_after=$(curl -s -o /dev/null -m 5 -w %{http_code} http://127.0.0.1:8104/health)"
echo END
