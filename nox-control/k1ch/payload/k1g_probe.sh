#!/bin/bash
# probe ungated VAE mirrors (HEAD only, no token)
for u in Kijai/flux-fp8/resolve/main/flux-vae-bf16.safetensors Comfy-Org/flux1-schnell/resolve/main/ae.safetensors camenduru/FLUX.1-dev/resolve/main/ae.safetensors cocktailpeanut/xulf-dev/resolve/main/ae.safetensors; do
 echo "$u $(curl -sIL -m 20 -o /dev/null -w '%{http_code} %{size_download}' https://huggingface.co/$u) $(curl -sIL -m 20 https://huggingface.co/$u | grep -i -E '^content-length' | tail -1 | tr -d '\r')"; done
cd /workspace/nox/build_k1x/sd.cpp && grep -n -i -E 'option\(SD_(CUDA|FLASH)|CUTLASS_PATH' CMakeLists.txt | head; git log -1 --format=%h
cd /workspace/nox/ComfyUI; grep -i -E 'gguf|torch' requirements.txt; /workspace/nox/venv_pkg/bin/pip install --dry-run -r requirements.txt 2>&1 | tail -6 | cut -c1-300
curl -s -m10 -o /dev/null -w 'gh %{http_code}\n' https://github.com/city96/ComfyUI-GGUF
