echo "K1: r6_probe2 (read-only; help text of sd flags, file names/sizes, timing lines from logs; no prompts)"
export RUNNER_TRACKING_ID=""
N=/workspace/nox; SD=$N/bin/sd
$SD --help 2>&1 | grep -n -i -E -- "--mode|serve|listen|--fa |diffusion-fa|taesd|cache-mode|cache-option|offload|clip-on-cpu|vae-on-cpu|--steps|--sampling|flow-shift|type |--lora|lora-apply" | cut -c1-210 | head -40
echo "--- turbo/lora/zimage/klein file names+sizes"
find $N/models -maxdepth 5 \( -iname '*turbo*' -o -iname '*lora*' -o -iname '*klein*' -o -iname '*z_image*' -o -iname '*z-image*' -o -iname '*hyper*' \) 2>/dev/null | head -12 | while read f; do echo "$(stat -c %s "$f" 2>/dev/null) $f" | sed "s#$N/##"; done
echo "--- states"; for f in state/flux.off state/draw_hold_s state/orch/chat_hold; do [ -e $N/$f ] && echo "$f exists mtime_age_s=$(( $(date +%s) - $(stat -c %Y $N/$f) )) val=$(head -c 12 $N/$f 2>/dev/null | tr -dc '0-9.')"; done
echo "--- sd timing lines in any recent log (numbers only)"
grep -rhoE "(loading tensors completed|sampling completed|decode_first_stage completed|generate_image completed|get_learned_condition completed|generating image: [0-9]+/[0-9]+).{0,50}" $N/state $N/logs /var/log/nox_imgsvc.log /tmp/*.log 2>/dev/null | head -12
ls -t $N/state/advisor_images 2>/dev/null | head -3 | while read f; do echo "img $(stat -c '%s %Y' $N/state/advisor_images/$f)"; done
echo "supervisor imgsvc cmd: $(supervisorctl status nox_imgsvc | awk '{print $2,$3,$4,$5}')"
echo "sd_procs_now=$(pgrep -fc '/bin/sd ')"
echo "taef1_present=$(ls $N/models/flux/taef1.* | wc -l) draw_calls_logged=$(grep -c . $N/state/draw_selfeval.jsonl 2>/dev/null)"
for f in $N/state/draw_selfeval*; do [ -f $f ] && tail -15 $f | $N/venv/bin/python -I -c '
import sys,json
r=[]
for l in sys.stdin:
    try:o=json.loads(l)
    except Exception: continue
    r.append((o.get("gen_s"),o.get("ms"),o.get("score"),o.get("retried")))
print("selfeval gen_s,ms,score,retried",r)'; done
echo END
