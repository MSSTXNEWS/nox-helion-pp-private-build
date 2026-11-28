echo "K1: r6_probe (read-only, numbers/codes only, no GPU load)"
export RUNNER_TRACKING_ID=""
N=/workspace/nox; SD=$N/bin/sd
echo "sd_size=$(stat -c %s $SD 2>/dev/null) sd_mtime=$(stat -c %Y $SD 2>/dev/null) sd_ver=$($SD --version 2>&1 | head -1 | grep -oE '[0-9a-f]{7,}|v?[0-9]+\.[0-9]+(\.[0-9]+)?' | head -2 | tr '\n' ' ')"
H=$($SD --help 2>&1); for f in diffusion-fa "--fa" taesd vae-tiling offload-to-cpu clip-on-cpu vae-on-cpu "cache-mode" "--cache" "sampling-method" "--lora" "flow-shift" "vae-conv-direct" "diffusion-conv-direct" "--mode" "serve" "--threads"; do echo "flag[$f]=$(echo "$H" | grep -c -- "$f")"; done
ls $N/bin | grep -iE '^sd' | tr '\n' ' '; echo
echo "server_bins=$(ls $N/bin | grep -ciE 'sd.*serv|serv.*sd')"
for f in $N/models/flux/*; do echo "flux_file $(basename $f) $(stat -c %s $f)"; done 2>/dev/null | sed 's/safetensors/st/' | head -20
echo "t5_size=$(stat -c %s $N/models/first/city96/t5-v1_1-xxl-encoder-gguf/t5-v1_1-xxl-encoder-Q8_0.gguf 2>/dev/null)"
echo "ls_taesd=$(find $N/models -maxdepth 4 -iname '*taesd*' -o -maxdepth 4 -iname '*taef1*' 2>/dev/null | wc -l) ls_turbo_lora=$(find $N/models -maxdepth 4 -iname '*turbo*' 2>/dev/null | wc -l)"
echo "disk_free_gb=$(df -BG --output=avail /workspace | tail -1 | tr -dc 0-9) ram_free_mb=$(free -m | awk '/Mem:/{print $7}') ram_total_mb=$(free -m | awk '/Mem:/{print $2}') cpu=$(nproc)"
echo "gpu_used_free_total_mib=$(nvidia-smi --query-gpu=memory.used,memory.free,memory.total --format=csv,noheader,nounits | tr -d ' ')"
echo "gpu_name=$(nvidia-smi --query-gpu=name --format=csv,noheader | tr ' ' '_')"
echo "--- selfeval log (gen_s, ms, score only)"
L=$N/state/draw_selfeval.log; [ -f $L ] || L=$(ls $N/state/*selfeval* 2>/dev/null | head -1)
[ -n "$L" ] && tail -40 "$L" | $N/venv/bin/python -I -c '
import sys,json
rows=[]
for ln in sys.stdin:
    try: o=json.loads(ln[ln.index("{"):])
    except Exception: continue
    rows.append((o.get("gen_s"),o.get("ms"),o.get("score"),o.get("retried")))
print("n",len(rows)); print("gen_s,ms,score,retried:",rows[-15:])'
echo "--- imgsvc/draw durations in recent logs (numbers only)"
for f in /var/log/nox_imgsvc.log $N/state/draw*.log; do [ -f "$f" ] && echo "log $(basename $f) lines=$(wc -l < $f) tail_nums: $(tail -200 $f | grep -oE '(seconds|sec|elapsed|gen_s|ms)[=": ]+[0-9.]+' | tail -12 | tr '\n' ' ')"; done
echo "--- sd run timing breakdown from last sd stderr if logged"; ls -t $N/state/*sd* 2>/dev/null | head -2
echo "pagecache_flux_cached_mb=$(free -m | awk '/Mem:/{print $6}')"
echo END
