#!/bin/bash
# k1g: hardlink FLUX files into models/flux/{unet,clip,vae}, sha256 in bg
[ -e /workspace/nox/channel/STOP ] && { echo STOP; exit 0; }
S=/workspace/nox/models/_k1x_incoming; D=/workspace/nox/models/flux
mkdir -p $D/unet $D/clip $D/vae /workspace/nox/state/k1g
ln_() { [ -e "$2" ] || cp -al "$1" "$2"; ls -la "$2" | cut -c1-140; }
ln_ $S/city96__FLUX.1-schnell-gguf__flux1-schnell-Q4_K_S.gguf $D/unet/flux1-schnell-Q4_K_S.gguf
ln_ $S/silveroxides__Chroma1-HD-GGUF__Chroma1-HD-Q4_0.gguf $D/unet/Chroma1-HD-Q4_0.gguf
ln_ $S/comfyanonymous__flux_text_encoders__clip_l.safetensors $D/clip/clip_l.safetensors
ln_ $S/comfyanonymous__flux_text_encoders__t5xxl_fp8_e4m3fn.safetensors $D/clip/t5xxl_fp8_e4m3fn.safetensors
nohup nice -n 19 bash -c "cd $D; sha256sum unet/*.gguf clip/*.safetensors > /workspace/nox/state/k1g/flux_sha256.txt 2>&1; echo done >> /workspace/nox/state/k1g/flux_sha256.txt" >/dev/null 2>&1 &
echo started
