#!/bin/bash
N=/workspace/nox; P=$N/state/lanes_repo/nox-control/k1ch/payload; S=$N/state/k1l; mkdir -p $S $N/models/audio/demucs
cat > $S/jobs2.json <<'J'
[["minicheck-weights",["lytang/MiniCheck-Flan-T5-Large"],"^(model\\.safetensors|pytorch_model\\.bin)$",4,"spec/minicheck"],
 ["ace-step-1.5",["ACE-Step/Ace-Step1.5","search:ACE-Step|ACE-Step.*1\\.5"],"^(?!\\.git).*\\.(safetensors|json|txt|model|py|yaml)$",14,"audio/ace-step-1.5"],
 ["qwen-image-edit-q4ks",["QuantStack/Qwen-Image-Edit-GGUF","search:Qwen-Image-Edit-GGUF|Qwen-Image-Edit"],"Q4_K_S\\.gguf$",13,"flux/qwen-image-edit"],
 ["qwen-image-vae",["Comfy-Org/Qwen-Image_ComfyUI"],"split_files/vae/qwen_image_vae\\.safetensors$",1,"flux/qwen-image-edit"],
 ["qwen25vl-te",["unsloth/Qwen2.5-VL-7B-Instruct-GGUF"],"(Qwen2\\.5-VL-7B-Instruct-Q4_K_M\\.gguf|mmproj-F16\\.gguf)$",6,"flux/qwen-image-edit"]]
J
nohup nice -n 19 ionice -c3 bash -c "python3 -u $P/k1l_hfdl.py $S/jobs2.json > $S/dl2.log 2>&1" > /dev/null 2>&1 &
# demucs: pip + htdemucs weights по прямому URL (Meta, MIT)
nohup nice -n 19 bash -c "
$N/venv_pkg/bin/pip install -q demucs > $S/pip_demucs.log 2>&1; printf 'demucs\t%s\trc=%s\tMIT\n' \"\$($N/venv_pkg/bin/pip show demucs | grep ^Version)\" \$? >> $S/pip_receipts.tsv
f=$N/models/audio/demucs/htdemucs_955717e8-8726e21a.th; curl -sfL --retry 3 -o \$f https://dl.fbaipublicfiles.com/demucs/hybrid_transformer/955717e8-8726e21a.th; printf 'htdemucs\t%s\trc=%s\t%s\n' \$(sha256sum \$f | cut -c1-64) \$? \$(stat -c %s \$f) >> $S/pip_receipts.tsv
" > /dev/null 2>&1 &
echo started
