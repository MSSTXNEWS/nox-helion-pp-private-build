# -*- coding: utf-8 -*-
"""#17 Студии: писатель (план->черновик->критик->правка), фото (ComfyUI/flux), видео (ComfyUI-workflow или ffmpeg-сборка кадров).
Нет движка -> HOLD. Рабочие workflow ComfyUI кладутся владельцем в state/comfy_workflows/{photo,video}.json с плейсхолдерами {{PROMPT}} {{SEED}} {{W}} {{H}}."""
import glob, json, os, random, subprocess, sys, time, urllib.request
from common import ROOT, STATE, port, ask, sys_msg, hold, have, trace, ban
import cascade

# ---- писатель ----
def write(brief, kind="статья", words=600, rounds=2, author="body", critic="opus"):
    """Многопроходное письмо: план -> черновик -> критик (другая модель) -> правка. Возвращает dict с текстом и трассой."""
    plan = ask(author, [sys_msg("Ты писатель."), {"role": "user", "content": f"Составь краткий план ({kind}, ~{words} слов) по заданию:\n{brief}"}], 400)
    if plan is None: return hold("модель-писатель недоступна (порт %s)" % author)
    draft = ask(author, [sys_msg("Ты писатель. Живой язык, без клише и канцелярита."), {"role": "user", "content": f"Задание: {brief}\nПлан:\n{plan}\nНапиши {kind} ~{words} слов."}], 1800) or ""
    log = [dict(round=0, len=len(draft))]
    for i in range(rounds):
        crit = ask(critic, [sys_msg("Ты строгий редактор."), {"role": "user", "content": f"Задание: {brief}\nТекст:\n{draft}\nДай 3–5 конкретных правок (факты не придумывай, клише, ритм, структура)."}], 500)
        if not crit: break
        new = ask(author, [sys_msg("Ты писатель."), {"role": "user", "content": f"Текст:\n{draft}\nПравки редактора:\n{crit}\nПерепиши с учётом правок, верни только текст."}], 1800)
        if not new: break
        draft = new; log.append(dict(round=i + 1, critic=crit[:300], len=len(draft)))
    trace("writer", dict(brief=brief, kind=kind, text=draft, log=log))
    return dict(status="OK", text=draft, plan=plan, log=log)

# ---- ComfyUI ----
HERE = os.path.dirname(os.path.abspath(__file__))
def discover_flux():
    """Находит на диске (ROOT/models/**) flux-веса и спутники. -> dict(kind=unet|gguf|ckpt, unet, t5, clip_l, vae, missing=[...]) либо None если flux нет.
    Размер: единый чекпойнт flux ~17 ГБ (ckpt); ~11-13 ГБ = раздельный UNet (нужны t5xxl, clip_l, ae/vae); .gguf = UNETLoaderGGUF."""
    files = [f for f in glob.glob(ROOT + "/models/**/*", recursive=True) if os.path.isfile(f) and f.lower().endswith((".safetensors", ".gguf", ".sft"))]
    def pick(pred): 
        c = sorted(f for f in files if pred(os.path.basename(f).lower())); return c[0] if c else None
    unet = pick(lambda n: "flux" in n and not any(x in n for x in ("vae", "ae.", "clip", "t5", "lora")))
    if not unet: return None
    big = [f for f in files if f == unet and os.path.getsize(f) > 15 * 2**30]
    t5 = pick(lambda n: "t5xxl" in n); cl = pick(lambda n: "clip_l" in n or n.startswith("clip-l")); vae = pick(lambda n: n in ("ae.safetensors", "ae.sft") or ("flux" in n and "vae" in n) or n.startswith("ae."))
    cd = comfy_dir()   # спутники, уже лежащие в ComfyUI/models/{clip,vae} (скачаны setup_flux.sh или руками)
    if cd:
        cf = [f for f in glob.glob(cd + "/models/clip/*") + glob.glob(cd + "/models/vae/*") if f.lower().endswith((".safetensors", ".sft")) and os.path.exists(f)]
        def pc(pred):
            c = sorted(f for f in cf if pred(os.path.basename(f).lower())); return c[0] if c else None
        t5 = t5 or pc(lambda n: "t5xxl" in n); cl = cl or pc(lambda n: "clip_l" in n); vae = vae or pc(lambda n: n.startswith("ae.") or ("flux" in n and "vae" in n))
    kind = "gguf" if unet.endswith(".gguf") else "ckpt" if big else "unet"
    miss = [] if kind == "ckpt" else [n for n, v in (("t5xxl", t5), ("clip_l", cl), ("ae/vae", vae)) if not v]
    return dict(kind=kind, unet=unet, t5=t5, clip_l=cl, vae=vae, missing=miss)
def comfy_dir():
    for d in [os.environ.get("NOX_COMFY_DIR"), ROOT + "/ComfyUI", ROOT + "/comfyui", ROOT + "/apps/ComfyUI", "/opt/ComfyUI"]:
        if d and os.path.isfile(d + "/main.py"): return d
    return None
def link_models(fx, cdir):
    """Симлинки весов в каталоги ComfyUI (unet/clip/vae/checkpoints) — без копирования 11 ГБ. -> имена для workflow."""
    sub = {"unet": ("unet" if fx["kind"] != "ckpt" else "checkpoints"), "t5": "clip", "clip_l": "clip", "vae": "vae"}; names = {}
    for k, d in sub.items():
        src = fx["unet"] if k == "unet" else fx.get(k)
        if not src: continue
        dst = f"{cdir}/models/{d}"; os.makedirs(dst, exist_ok=True); t = f"{dst}/{os.path.basename(src)}"
        if not os.path.lexists(t):
            try: os.symlink(src, t)
            except OSError: pass
        names[k] = os.path.basename(src)
    return names
def comfy_up():
    return cascade._up(port("comfy"))
def ensure_comfy(wait=90):
    """Автозапуск ComfyUI если бинарь (main.py) есть; иначе честный HOLD. -> None если поднят, иначе HOLD."""
    if comfy_up(): return None
    cdir = comfy_dir()
    if not cdir: return hold("поднять ComfyUI :%d (нет main.py: положить в %s/ComfyUI или NOX_COMFY_DIR)" % (port("comfy"), ROOT))
    py = ROOT + "/venv/bin/python"; py = py if os.path.exists(py) else sys.executable
    try:
        os.makedirs(STATE, exist_ok=True)
        subprocess.Popen([py, "main.py", "--listen", "127.0.0.1", "--port", str(port("comfy"))], cwd=cdir, stdout=open(STATE + "/comfyui.log", "ab"), stderr=subprocess.STDOUT, start_new_session=True)
    except Exception as e: return hold("ComfyUI не запустился: %s" % str(e)[:80])
    t0 = time.time()
    while time.time() - t0 < wait:
        if comfy_up(): return None
        time.sleep(2)
    return hold("ComfyUI запущен, но :%d не отвечает за %dс (см. state/comfyui.log)" % (port("comfy"), wait))
def photo_status():
    """Готовность рисования без запуска: веса, workflow, ComfyUI. -> dict."""
    fx = discover_flux(); wfname = {"unet": "photo", "gguf": "photo_gguf", "ckpt": "photo_ckpt"}.get(fx["kind"]) if fx else None
    return dict(flux=fx, workflow=wfname, comfy_up=comfy_up(), comfy_dir=comfy_dir(),
                hold=None if (fx and not fx["missing"] and comfy_up()) else ("нет flux-весов в models/" if not fx else ("нет спутников flux: " + ",".join(fx["missing"])) if fx["missing"] else "поднять ComfyUI :%d%s" % (port("comfy"), "" if comfy_dir() else " (нет ComfyUI: setup_comfy.sh)")))
def _wf(name, **kw):
    """Workflow: владельческий state/comfy_workflows/<name>.json приоритетнее встроенного (рядом с кодом)."""
    p = f"{STATE}/comfy_workflows/{name}.json"
    if not os.path.exists(p): p = f"{HERE}/comfy_workflows/{name}.json"
    if not os.path.exists(p): return None
    s = open(p, encoding="utf-8").read()
    for k, v in kw.items(): s = s.replace("{{%s}}" % k.upper(), json.dumps(str(v))[1:-1])
    return json.loads(s)
def comfy_run(wf, wait=600):
    base = f"http://127.0.0.1:{port('comfy')}"
    try:
        r = json.load(urllib.request.urlopen(urllib.request.Request(base + "/prompt", data=json.dumps({"prompt": wf}).encode(), headers={"Content-Type": "application/json"}), timeout=20))
        pid = r["prompt_id"]; t0 = time.time()
        while time.time() - t0 < wait:
            h = json.load(urllib.request.urlopen(f"{base}/history/{pid}", timeout=20))
            if pid in h: return h[pid].get("outputs", {})
            time.sleep(2); cascade.touch()   # heartbeat аренды GPU на время долгой генерации
        return hold("ComfyUI таймаут")
    except Exception as e:
        return hold("ComfyUI недоступен: %s" % str(e)[:80])
def photo(prompt, w=1024, h=1024, seed=None):
    """запрос -> guard 3 запретов -> flux на диске? -> ComfyUI (автозапуск) -> аренда GPU (советники уступают) -> генерация -> /free + снятие аренды -> возврат советников."""
    b = ban(prompt)
    if b: return b
    fx = discover_flux()
    if not fx: return hold("нет flux-весов в %s/models (докачать flux)" % ROOT)
    if fx["missing"]: return hold("flux найден (%s), но нет спутников: %s — запустить deploy/studii/setup_flux.sh (t5xxl_fp8, clip_l, ae.safetensors)" % (os.path.basename(fx["unet"]), ", ".join(fx["missing"])))
    hh = ensure_comfy()
    if hh: return hh
    cdir = comfy_dir(); names = link_models(fx, cdir) if cdir else {k: os.path.basename(fx[k]) for k in ("t5", "clip_l", "vae") if fx.get(k)} | {"unet": os.path.basename(fx["unet"])}
    wf = _wf({"unet": "photo", "gguf": "photo_gguf", "ckpt": "photo_ckpt"}[fx["kind"]], prompt=prompt, seed=seed if seed is not None else random.randint(0, 2**31), w=w, h=h,
             unet=names.get("unet", ""), t5=names.get("t5", ""), clip_l=names.get("clip_l", ""), vae=names.get("vae", ""))
    if wf is None: return hold("нет workflow для flux-типа %s" % fx["kind"])
    with cascade.gpu("draw") as g:   # тёплые веса: аренда GPU, вытеснение советников, выгрузка после
        out = g if g.get("status") != "OK" else comfy_run(wf)
    trace("photo", dict(prompt=prompt, ok=not (isinstance(out, dict) and out.get("status") == "HOLD")))
    return out
def video_from_frames(frames_glob, out, fps=24, audio=None):
    """ffmpeg-сборка из готовых кадров (+аудио). Честно: это сборка, не генеративная модель."""
    if not have("ffmpeg"): return hold("нет ffmpeg")
    cmd = ["ffmpeg", "-y", "-framerate", str(fps), "-pattern_type", "glob", "-i", frames_glob] + (["-i", audio, "-shortest"] if audio else []) + ["-c:v", "libx264", "-pix_fmt", "yuv420p", out]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    return dict(status="OK", out=out) if r.returncode == 0 else hold("ffmpeg: " + r.stderr[-200:])
def video(prompt, seed=None):
    b = ban(prompt)
    if b: return b
    wf = _wf("video", prompt=prompt, seed=seed if seed is not None else random.randint(0, 2**31), w=768, h=512)
    if wf is None: return hold("нет state/comfy_workflows/video.json — сильной готовой видео-модели в карте нет (HOLD); доступна сборка video_from_frames")
    with cascade.gpu("draw") as g:
        return g if g.get("status") != "OK" else comfy_run(wf, wait=3600)
