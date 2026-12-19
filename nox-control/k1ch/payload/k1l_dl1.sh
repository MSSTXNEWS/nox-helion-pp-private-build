#!/bin/bash
N=/workspace/nox; P=$N/state/lanes_repo/nox-control/k1ch/payload; mkdir -p $N/state/k1l
cat > $N/state/k1l/jobs1.json <<'J'
[["sam2.1-hiera-tiny",["facebook/sam2.1-hiera-tiny"],"\\.(pt|safetensors)$|\\.yaml$",2,"vision/sam2.1-hiera-tiny"],
 ["paddleocr-vl",["search:PaddleOCR-VL|PaddlePaddle/PaddleOCR-VL"],"\\.(safetensors|json|py|model|jinja)$",3,"vision/paddleocr-vl-1.6"],
 ["demucs-htdemucs",["search:htdemucs|demucs"],"\\.(th|pt|safetensors|yaml)$",1,"audio/demucs"],
 ["real-esrgan",["ai-forever/Real-ESRGAN","search:Real-ESRGAN|esrgan"],"x4.*\\.(pth|safetensors)$",1,"vision/real-esrgan"],
 ["emotion2vec",["emotion2vec/emotion2vec_plus_large","search:emotion2vec|emotion2vec"],"\\.(pt|bin|safetensors|yaml|json)$",2,"emotion/emotion2vec"],
 ["birefnet",["ZhengPeng7/BiRefNet","search:BiRefNet|birefnet"],"\\.(safetensors|json|py)$",2,"vision/birefnet"],
 ["arch-router",["katanemo/Arch-Router-1.5B.gguf","search:Arch-Router|Arch-Router"],"Q4_K_M.*\\.gguf$",2,"spec/arch-router"],
 ["minicheck",["search:MiniCheck|MiniCheck"],"(Flan-T5|flan).*\\.(safetensors|bin|json|model)$|\\.(json|model)$",4,"spec/minicheck"],
 ["qwen3-asr",["search:Qwen3-ASR|Qwen/Qwen3-ASR"],"\\.(safetensors|json|txt)$",5,"voice/qwen3-asr-1.7b"]]
J
nohup nice -n 19 ionice -c3 python3 -u $P/k1l_hfdl.py $N/state/k1l/jobs1.json > $N/state/k1l/dl1.log 2>&1 &
echo started
