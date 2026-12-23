#!/usr/bin/env python3
"""Фоны интерфейса по референсам владельца: FLUX.1-schnell в уже стоящем ComfyUI, webp, выгрузка на Drive."""
import json, time, io, os, sys, random, subprocess, urllib.request, urllib.parse
C = "http://127.0.0.1:8188"; OUT = "/workspace/nox/staging/selfwrite/art"; os.makedirs(OUT, exist_ok=True)
S = ", cinematic matte painting, ultra detailed, volumetric light, deep shadows, no text, no letters, no people, no logo"
P = {
 "planet_valley": "a giant ringed planet and small moons rising above a misty mountain valley at dusk, burnt orange and amber sky",
 "black_sun": "a huge black sun eclipse with a thin golden corona over layered graphite mountain ridges, amber haze, monumental austere mood",
 "lake_sunset": "stylized layered mountain lake with pine forest at sunset, soft smooth shapes, peach amber and plum palette, big pale sun",
 "data_ridges": "glowing 3d terrain of data mountains made of fine light contour lines and particles, amber on dark graphite, perspective grid",
 "hud_rings": "deep space with huge concentric holographic mechanical rings and fine radial ticks, amber gold glow on black, lens flare",
 "neuro_brain": "a holographic brain made of thousands of glowing neural filaments and nodes, amber gold light on black background",
 "iso_city": "isometric view of a futuristic data center with layered glowing platforms, towers and light connections, amber and graphite",
 "mesa_gold": "majestic flat topped mesa cliff above autumn forest and river at golden hour, warm fog, epic landscape",
 "copper_planet": "close view of a copper colored planet with glowing atmosphere rim against black starfield, dramatic side light",
 "violet_terrain": "glossy 3d isometric mountain chart landscape in violet and turquoise, soft studio glow, dark navy background",
 "teal_core": "holographic isometric data core with concentric platforms and light beams, cyan teal on deep dark background",
 "violet_amber_flow": "abstract flowing ribbons of light in violet and amber on near black background, smooth depth of field",
}
def api(path, data=None):
    r = urllib.request.Request(C + path, data=json.dumps(data).encode() if data else None, headers={"Content-Type": "application/json"})
    return urllib.request.urlopen(r, timeout=60).read()
def wf(text, seed, name):
    return {"1": {"class_type": "UnetLoaderGGUF", "inputs": {"unet_name": "flux1-schnell-Q4_K_S.gguf"}},
            "2": {"class_type": "DualCLIPLoader", "inputs": {"clip_name1": "clip_l.safetensors", "clip_name2": "t5xxl_fp8_e4m3fn.safetensors", "type": "flux"}},
            "3": {"class_type": "VAELoader", "inputs": {"vae_name": "ae.safetensors"}},
            "4": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 0], "text": text}},
            "5": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["4", 0]}},
            "6": {"class_type": "EmptySD3LatentImage", "inputs": {"width": 1536, "height": 896, "batch_size": 1}},
            "7": {"class_type": "KSampler", "inputs": {"model": ["1", 0], "positive": ["4", 0], "negative": ["5", 0], "latent_image": ["6", 0], "seed": seed, "steps": 4, "cfg": 1.0, "sampler_name": "euler", "scheduler": "simple", "denoise": 1.0}},
            "8": {"class_type": "VAEDecodeTiled", "inputs": {"samples": ["7", 0], "vae": ["3", 0], "tile_size": 512, "overlap": 64, "temporal_size": 64, "temporal_overlap": 8}},
            "9": {"class_type": "SaveImage", "inputs": {"images": ["8", 0], "filename_prefix": "noxart_" + name}}}
from PIL import Image
done = 0
for i, (name, text) in enumerate(P.items()):
    dst = "%s/%s.webp" % (OUT, name)
    if os.path.exists(dst): done += 1; continue
    t = time.time()
    try:
        pid = json.loads(api("/prompt", {"prompt": wf(text + S, 7700 + i, name)}))["prompt_id"]
        while time.time() - t < 900:
            h = json.loads(api("/history/" + pid))
            if pid in h: break
            time.sleep(3)
        imgs = h[pid]["outputs"]["9"]["images"][0]
        raw = api("/view?" + urllib.parse.urlencode({"filename": imgs["filename"], "subfolder": imgs.get("subfolder", ""), "type": imgs.get("type", "output")}))
        Image.open(io.BytesIO(raw)).convert("RGB").save(dst, "WEBP", quality=80, method=6)
        r = subprocess.run(["rclone", "copyto", dst, "k1drive:OUT/art/%s.webp" % name], capture_output=True, timeout=180)
        done += 1; print(name, "ok", round(time.time() - t), "s", os.path.getsize(dst) // 1024, "KB upload_rc", r.returncode, flush=True)
    except Exception as e: print(name, "ERR", str(e)[:300], flush=True)
print("DONE", done, "/", len(P), flush=True)
