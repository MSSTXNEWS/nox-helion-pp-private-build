# -*- coding: utf-8 -*-
"""Проба генераторов (slot7/slot8): что доступно на сервере. Только чтение; ничего тяжёлого не запускает, веса не грузит.
python3 probe_gen.py -> JSON: ComfyUI :8188, piper, whisper :8300, веса, VRAM (nvidia-smi), аренда GPU, готовность draw/sound."""
import json, shutil, subprocess, sys
import cascade, studio, voice
from common import port, have
def vram():
    if not have("nvidia-smi"): return "нет nvidia-smi"
    try:
        r = subprocess.run(["nvidia-smi", "--query-gpu=index,memory.used,memory.total", "--format=csv,noheader"], capture_output=True, text=True, timeout=10)
        return [l.strip() for l in r.stdout.splitlines()] or r.stderr[:100]
    except Exception as e: return str(e)[:80]
def common_root():
    from common import ROOT
    return ROOT
def probe():
    return dict(comfy=dict(port=port("comfy"), up=cascade._up(port("comfy"))), whisper=dict(port=port("whisper"), up=cascade._up(port("whisper"))),
                piper=have("piper"), ffmpeg=have("ffmpeg"), voice_device=cascade.device("sound"), vram=vram(), lease=cascade.lease_info(),
                flux=studio.photo_status(), gigaam=voice.gigaam_status(), piper_ru=(voice.tts_piper.__doc__ and dict(binary=have('piper'), model=bool(__import__('glob').glob(common_root() + '/models/**/ru_RU*.onnx', recursive=True)))),
                generators={k: cascade.gen_status(k) for k in cascade.GEN})
if __name__ == "__main__": print(json.dumps(probe(), ensure_ascii=False, indent=1))
