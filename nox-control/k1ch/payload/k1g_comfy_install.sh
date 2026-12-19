#!/bin/bash
[ -e /workspace/nox/channel/STOP ] && { echo STOP; exit 0; }
L=/workspace/nox/state/k1g/comfy_install.log; exec >$L 2>&1
set -x
df -BG /workspace | tail -1
V=/workspace/nox/venv_comfy
[ -d $V ] || python3 -m venv $V
echo /workspace/nox/venv_pkg/lib/python3.10/site-packages > $V/lib/python3.10/site-packages/zz_pkg.pth
cd /workspace/nox/ComfyUI
grep -v -i -E '^(torch|torchvision|torchaudio)([=<> ]|$)' requirements.txt > /workspace/nox/state/k1g/req_notorch.txt
nice -n 19 $V/bin/pip install -q -r /workspace/nox/state/k1g/req_notorch.txt gguf
echo PIP_RC=$?
[ -d custom_nodes/ComfyUI-GGUF ] || git clone --depth 1 https://github.com/city96/ComfyUI-GGUF custom_nodes/ComfyUI-GGUF
git -C custom_nodes/ComfyUI-GGUF log -1 --format=%h
cat > extra_model_paths.yaml <<'Y'
nox_flux:
  base_path: /workspace/nox/models/flux/
  unet: unet/
  diffusion_models: unet/
  text_encoders: clip/
  clip: clip/
  vae: vae/
Y
$V/bin/python -c "import torch,gguf,aiohttp,yaml;print('torch',torch.__version__,torch.cuda.is_available())"
echo INSTALL_DONE
