echo "K1: cr_sdh"; N=/workspace/nox
$N/bin/sd --help 2>&1 | grep -E "^\s*(-M|-i,|--init|--strength|--mask|--img|--mode|-m,|--control|--inpaint|--increase|--ref)|mode|mask|strength|init-img|init_img" | cut -c1-130 | head -20
echo "--- last stderr tail of img2img attempt:"; A=$(ls -t $N/state/assets | head -1)
CUDA_VISIBLE_DEVICES="" $N/bin/sd -M img2img -i $N/state/assets/$A/_last_in.png --strength 0.7 --diffusion-model $N/models/flux/flux1-schnell-q4_0.gguf -p test -o /tmp/x.png -W 256 -H 256 --steps 1 2>&1 | grep -iE "error|unknown|invalid|usage|required" | head -5 | cut -c1-160
echo END
