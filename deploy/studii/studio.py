# -*- coding: utf-8 -*-
"""#17 Студии: писатель (план->черновик->критик->правка), фото (ComfyUI/flux), видео (ComfyUI-workflow или ffmpeg-сборка кадров).
Нет движка -> HOLD. Рабочие workflow ComfyUI кладутся владельцем в state/comfy_workflows/{photo,video}.json с плейсхолдерами {{PROMPT}} {{SEED}} {{W}} {{H}}."""
import json, os, random, subprocess, time, urllib.request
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
def _wf(name, **kw):
    p = f"{STATE}/comfy_workflows/{name}.json"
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
    """запрос -> guard 3 запретов -> аренда GPU (советники уступают) -> ComfyUI -> /free + снятие аренды -> возврат советников."""
    b = ban(prompt)
    if b: return b
    wf = _wf("photo", prompt=prompt, seed=seed if seed is not None else random.randint(0, 2**31), w=w, h=h)
    if wf is None: return hold("нет state/comfy_workflows/photo.json (положить рабочий flux-workflow с {{PROMPT}})")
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
