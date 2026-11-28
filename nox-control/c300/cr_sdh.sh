echo "K1: cr_sdh2"; N=/workspace/nox
$N/bin/sd --help 2>&1 | grep -E "^\s*(-i,|--init-img|--strength|--mask|--ref-image|-r,)" | cut -c1-140 | head -8
A=$(ls -t $N/state/assets | head -1)
CUDA_VISIBLE_DEVICES="" $N/bin/sd -i $N/state/assets/$A/_last_in.png --strength 0.7 --diffusion-model $N/models/flux/flux1-schnell-q4_0.gguf -p test -o /tmp/x.png -W 256 -H 256 --steps 1 2>&1 | grep -iE "^\[E\]|error|unknown" | head -4 | cut -c1-160
echo END
