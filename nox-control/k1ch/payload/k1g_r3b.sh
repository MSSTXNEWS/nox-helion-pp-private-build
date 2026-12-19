#!/bin/bash
V=/workspace/nox/venv_comfy/bin/python
$V -c "
import transformers,spandrel,demucs,sys
print('tf',transformers.__version__,'spandrel',spandrel.__version__ if hasattr(spandrel,'__version__') else '?')
from transformers import Sam2Model,Sam2Processor;print('sam2 ok')
" 2>&1|tail -4
$V -c "import demucs.states as s;print('states ok')" 2>&1|tail -2
$V -m pip list 2>/dev/null | grep -i -E '^(demucs|lameenc|julius|einops|scipy|numpy|pillow|opencv|soundfile|torchaudio|openunmix|dora)' 
ffmpeg -hide_banner -filters 2>/dev/null | grep -E ' (subtitles|drawtext|testsrc|sine) '
ffmpeg -hide_banner -encoders 2>/dev/null | grep -E 'libx264|aac|mov_text'
ls /workspace/nox/ComfyUI/input; cat /workspace/nox/models/vision/sam2.1-hiera-tiny/config.json | head -c 300
ls /workspace/nox/models/warm/image-guard-20261215/nsfw_image_detection; cat /workspace/nox/models/warm/image-guard-20261215/nsfw_image_detection/labels.json | head -c 200
nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader
