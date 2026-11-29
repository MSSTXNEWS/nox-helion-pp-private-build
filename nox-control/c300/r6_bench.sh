echo "K1: r6_bench (GPU, ~6 min; ONLY via GPU_QUEUE after the training circle; neutral prompts; numbers only)"
export RUNNER_TRACKING_ID=""
N=/workspace/nox; SD=$N/bin/sd; FD=$N/models/flux; T5=$N/models/first/city96/t5-v1_1-xxl-encoder-gguf/t5-v1_1-xxl-encoder-Q8_0.gguf
[ -e $N/BODY_LOCK ] && { echo "BODY_LOCK busy abort"; echo END; exit 0; }
pgrep -f 'train_dpo.py' >/dev/null && { echo "TRAIN_ACTIVE abort"; echo END; exit 0; }
[ "$(curl -s -m 5 -o /dev/null -w '%{http_code}' http://127.0.0.1:8104/health)" = 200 ] || { echo "BODY_DOWN abort"; echo END; exit 0; }
read U T <<< "$(nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader,nounits | tr -d ',')"; FREE=$((T-U)); echo "vram_free_mib=$FREE"
[ $FREE -lt 12000 ] && { echo "VRAM_LOW abort"; echo END; exit 0; }
TE=""; [ $FREE -lt 15000 ] && TE="--backend te=cpu"; echo "te_cpu=$([ -n "$TE" ] && echo 1 || echo 0)"
O=$(mktemp -d); P=("a red apple on a wooden table, soft window light" "a small lighthouse on a rocky coast at sunset, painting" "a cat sleeping on a green sofa, photo")
run(){ # name res steps extra
  n=$1; r=$2; s=$3; shift 3
  for i in 0 1 2; do
    t0=$(date +%s.%N)
    $SD --diffusion-model $FD/flux1-schnell-q4_0.gguf --vae $FD/ae.safetensors --clip_l $FD/clip_l.safetensors --t5xxl $T5 -p "${P[$i]}" --cfg-scale 1.0 --sampling-method euler --steps $s -W $r -H $r --seed $((100+i)) -t 8 -o $O/${n}_$i.png $TE "$@" 2> $O/${n}_$i.err >/dev/null; rc=$?
    t1=$(date +%s.%N)
    echo "$n run$i rc=$rc wall=$(awk "BEGIN{printf \"%.1f\", $t1-$t0}") $(grep -oE '(loading tensors completed, taking [0-9.]+s|sampling completed, taking [0-9.]+s|decode_first_stage completed, taking [0-9.]+s|get_learned_condition completed, taking [0-9.]+ ?m?s)' $O/${n}_$i.err | sed -E 's/ completed, taking /=/' | tr '\n' ' ') size=$(stat -c %s $O/${n}_$i.png 2>/dev/null)"
  done
}
run A_base 768 4
run B_fa 768 4 --flash-attn on
run C_fa704 704 4 --flash-attn on
run D_fa3 768 3 --flash-attn on
# quality: VLM score (slot 3, 3 images per variant) via draw_selfeval
$N/venv/bin/python -I - $O <<'PY'
import sys,glob,os; sys.path[:0]=["/workspace/nox/mods"]
import draw_selfeval as DS
P=["a red apple on a wooden table, soft window light","a small lighthouse on a rocky coast at sunset, painting","a cat sleeping on a green sofa, photo"]
for v in ("A_base","B_fa","C_fa704","D_fa3"):
    sc=[]
    for i in range(3):
        f="%s/%s_%d.png"%(sys.argv[1],v,i)
        try: e=DS.evaluate(f,P[i],timeout=60); sc.append(e["score"] if e else None)
        except Exception: sc.append(None)
    print("vlm",v,sc)
PY
echo "vram_free_after_mib=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits)"
rm -rf $O; echo END
