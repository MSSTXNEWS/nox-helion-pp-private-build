# -*- coding: utf-8 -*-
"""Медиа-оркестровка (канон): V10E-03, V10E-03-01 (FLUX q4_0 / ACE-Step-1.5), V10E-03-02 (возврат консилиума), C10G-2EVI0WAW5P7L-{IDIEZQ,A0SDVJ}, I45.
Бэкенд (ComfyUI :8500, ACE-Step) подставляется функцией; без живого сервера — HOLD с тегом, а логика (идемпотентность, хеш, возобновление) проверяется синтетикой."""
import hashlib, json, os, time
from common import STATE, ban, hold, trace
PROFILES = {"flux_q4_0": dict(kind="image", engine="comfy", port=8500, needs=["flux1-dev-q4_0.gguf", "t5xxl", "clip_l", "ae"], default_deadline_s=900),
            "ace_step_1_5": dict(kind="audio", engine="ace", port=None, needs=["ACE-Step-1.5"], default_deadline_s=600)}
def live_tag(profile, have_health): return None if have_health else hold("HOLD:server-live — %s: нужен живой health + экспорт ComfyUI :8500/ACE-Step (источник отчёта, не доказательство)" % profile, profile=profile)
class MediaJobs:
    """Реестр заданий: request_id -> один финал; у каждого — профиль, состояние, дедлайн, job_id, sha256 файла, resume-точка."""
    def __init__(s, path=None): s.path = path or os.path.join(STATE, "media_jobs.json"); s.j = {}; s._load()
    def _load(s):
        try: s.j = json.load(open(s.path))
        except Exception: s.j = {}
    def _save(s):
        try: os.makedirs(os.path.dirname(s.path), exist_ok=True); json.dump(s.j, open(s.path, "w"))
        except Exception: pass
    def submit(s, request_id, project, profile, prompt, backend, deadline_s=None, now=time.time):
        b = ban(prompt)
        if b: return b                                                      # три запрета: до аренды/запуска
        if request_id in s.j: return dict(s.j[request_id], replay=True)     # повтор: ровно один финал
        p = PROFILES[profile]; r = dict(request_id=request_id, project=project, profile=profile, state="queued", deadline=now() + (deadline_s or p["default_deadline_s"]), job_id="job-" + hashlib.sha1(request_id.encode()).hexdigest()[:8], preview=None, final=None, sha256=None, resume_from=None, revision=1, final_count=0)
        s.j[request_id] = r; s._save()
        try:
            out = backend(profile, prompt)                                   # {preview:bytes?, final:bytes}
            if out is None: r["state"] = "HOLD"; r["hold"] = "HOLD:server-live"; s._save(); return dict(r)
            if out.get("preview"): r["preview"] = hashlib.sha256(out["preview"]).hexdigest()[:12]; r["state"] = "preview"
            if out.get("final") is not None: r["final"] = True; r["sha256"] = hashlib.sha256(out["final"]).hexdigest(); r["state"] = "final"; r["final_count"] = 1
            s._save()
        except Exception as e: r["state"] = "failed"; r["error"] = str(e)[:100]; r["resume_from"] = r["job_id"]; s._save()
        return dict(r)
    def get(s, request_id, project):
        r = s.j.get(request_id)
        if r and r["project"] != project: return hold("данные другого проекта недоступны")
        return r
    def resume_after_lease(s, request_id):
        """после потери аренды: незавершённые (queued/preview/failed) возобновляются с job_id; готовые не перезапускаются."""
        r = s.j[request_id]
        return dict(action="none", state=r["state"]) if r["state"] == "final" else dict(action="resume", job_id=r["job_id"], from_state=r["state"])
    def correct(s, request_id, correction):
        r = s.j[request_id]; r["revision"] += 1; r.setdefault("corrections", []).append(correction); r["state"] = "queued"; r["final"] = None; r["final_count"] = 0; s._save(); return r
def check_wav(b, min_s=0.1):
    """декодируемая ненулевая дорожка заданной длины."""
    import io, wave, array
    try:
        with wave.open(io.BytesIO(b)) as w: n = w.getnframes(); sr = w.getframerate(); a = array.array("h"); a.frombytes(w.readframes(n))
    except Exception as e: return dict(ok=False, why="не декодируется: %s" % e)
    return dict(ok=n / sr >= min_s and any(a), seconds=round(n / sr, 3), nonzero=any(a))
def check_png(b, w, h):
    import struct
    if b[:8] != b"\x89PNG\r\n\x1a\n": return dict(ok=False, why="не PNG")
    W, H = struct.unpack(">II", b[16:24]); return dict(ok=(W, H) == (w, h), size=(W, H))

class ConsiliumState:
    """V10E-03-02: сохраняется run_id, версии тезисов, незакрытые проверки до уступки слота; после медиа — восстановление, повторная проверка доступа и версии поручения."""
    def __init__(s): s.snap = {}
    def yield_slot(s, run_id, theses, open_checks, order_version, project):
        s.snap[run_id] = dict(theses={k: dict(v) for k, v in theses.items()}, open_checks=list(open_checks), order_version=order_version, project=project, seen_events=set())
        return dict(saved=True, run_id=run_id)
    def restore(s, run_id, access_ok, current_order_version, project, event_id=None):
        r = s.snap.get(run_id)
        if not r: return hold("нет контрольной точки")
        if r["project"] != project: return hold("данные другого проекта")
        if not access_ok: return hold("право доступа отозвано")
        if event_id in r["seen_events"]: return dict(status="DUP", note="повтор доставки события: игнорируется")
        if event_id: r["seen_events"].add(event_id)
        return dict(status="OK", theses=r["theses"], open_checks=r["open_checks"], order_stale=r["order_version"] != current_order_version)
    def owner_edit(s, run_id, thesis, text): s.snap[run_id]["theses"][thesis]["text"] = text; s.snap[run_id]["theses"][thesis]["v"] = s.snap[run_id]["theses"][thesis].get("v", 1) + 1

class StreamMarks:
    """IDIEZQ/A0SDVJ: у первого события UI, звучащей речи и готового файла — собственные метки; поток ответа с message_id; ровно один результат при обрыве/повторе."""
    def __init__(s): s.m = {}; s.results = {}
    def mark(s, mid, name, t): s.m.setdefault(mid, {}).setdefault(name, t)          # первая метка не перезаписывается
    def stream(s, mid, chunks, cancel_after=None):
        out = []
        for i, c in enumerate(chunks):
            if cancel_after is not None and i >= cancel_after: break
            out.append(dict(message_id=mid, seq=i, text=c))
        return out
    def deliver_result(s, mid, key): return s.results.setdefault((mid, key), dict(message_id=mid, key=key, n=1))
