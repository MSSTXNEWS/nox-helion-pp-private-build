#!/bin/bash
df -BG /workspace | tail -1
for d in real-esrgan sam2.1-hiera-tiny birefnet; do echo == $d; ls -la /workspace/nox/models/vision/$d | head -8 | cut -c1-120; done
echo == demucs; find /workspace/nox/models/audio/demucs | head -12
for v in venv_pkg venv_comfy venv venv_vibe feature_venv; do P=/workspace/nox/$v/bin/python; [ -x $P ] && echo $v $($P -c "
import importlib.util as u
print({m:bool(u.find_spec(m)) for m in ['realesrgan','basicsr','spandrel','sam2','demucs','torchaudio','cv2','PIL','transformers','onnxruntime','soundfile']})" 2>&1|tail -1); done
W=/workspace/nox/web/pkg/server; sed -n 40,76p $W/creative_proxy.py | cut -c1-200; sed -n 180,225p $W/creative_proxy.py | cut -c1-200
ls /workspace/nox/models/warm/image-guard-20261215 /workspace/nox/models/warm/image-guard-20261215/* | head -20
grep -n -i -E 'guard|moder|nsfw' $W/creative_proxy.py /workspace/nox/imgsvc/image_service.py /workspace/nox/imgsvc/flux2_canonical.py | head -20 | cut -c1-200
