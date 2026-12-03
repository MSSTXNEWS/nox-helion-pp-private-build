# -*- coding: utf-8 -*-
"""Служба студий NOX (stdlib): 127.0.0.1:8791 (env NOX_STUDII_PORT / NOX_STUDII_HOST). Аналог razum_service.py.
GET  /health                      компактный статус: flux/GigaAM/piper/ComfyUI ready|HOLD, юр-корпус, обучение GATED
POST /voice/stt {pcm_b64,lang} | /voice/tts {text,lang} | /voice/vad {pcm_b64} | /voice/respond {pcm_b64}
POST /studio/photo {prompt,w,h,seed} | /studio/video {prompt,seed} | /studio/write {brief,kind,words,rounds}
POST /legal/search {jur,q,k} | /legal/case {facts} | /legal/oar {facts} | /legal/guard {text,jur}
POST /sensorium {text} | GET|POST /persona {text?} | POST /persona/initiative {open_tasks}
POST /media/submit {request_id,project,profile,prompt} | GET /media/get?request_id=&project= | GET /media/profiles
Принципы: три запрета (common.ban) по ВСЕМ текстовым полям ДО любого генератора; нет весов/ComfyUI/сервера -> HOLD в JSON (не падаем);
обучение не включаем (TRAIN_OK не создаём). Готовые модули не меняем — только вызываем."""
import base64, glob, json, os, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

PORT = int(os.environ.get("NOX_STUDII_PORT", "8791"))
HOST = os.environ.get("NOX_STUDII_HOST", "127.0.0.1")
TEXT_SKIP = {"pcm_b64"}

def _mod(name):
    """Ленивый импорт готового модуля; сломанный/отсутствующий -> None (ручка отдаст HOLD, служба жива)."""
    try: return __import__(name)
    except Exception as e:
        C.trace("service", dict(import_fail=name, err=str(e)[:120])); return None
def _texts(o, out=None):
    out = [] if out is None else out
    if isinstance(o, str): out.append(o)
    elif isinstance(o, dict): [_texts(v, out) for k, v in o.items() if k not in TEXT_SKIP]
    elif isinstance(o, (list, tuple)): [_texts(v, out) for v in o]
    return out
def guard_all(body):
    """Три запрета по всем текстовым полям тела (и по склейке) — ДО диспетчеризации в любой генератор."""
    ts = _texts(body)
    for t in ts + ["\n".join(ts)]:
        b = C.ban(t)
        if b: return b
    return None
def _pcm(b):
    try: return base64.b64decode(b.get("pcm_b64") or "")
    except Exception: return None
def _need(mod, name):
    return None if mod else C.hold("модуль %s недоступен (см. state/studii_traces/service.jsonl)" % name)

# ---------- voice ----------
def voice_stt(b):
    V = _mod("voice")
    if not V: return _need(V, "voice")
    pcm = _pcm(b)
    if not pcm: return C.hold("нет pcm_b64 (PCM16 mono 16кГц, base64)")
    t = V.stt(pcm, b.get("lang", "ru"))
    return dict(status="OK", text=t) if t is not None else C.hold("STT: ни GigaAM-v3, ни whisper-сервер (порт %d) не отвечают" % C.port("whisper"))
def voice_tts(b):
    V = _mod("voice")
    if not V: return _need(V, "voice")
    r = V.tts(b.get("text", ""), b.get("lang", "ru"))
    if isinstance(r, dict): return r
    pcm, sr = r
    return dict(status="OK", sr=sr, wav_b64=base64.b64encode(V.wav_bytes(pcm, sr)).decode())
def voice_vad(b):
    V = _mod("voice")
    if not V: return _need(V, "voice")
    pcm = _pcm(b)
    if not pcm: return C.hold("нет pcm_b64")
    vad, name = V.make_vad(); step = V.FRAME * 2; fr = [pcm[i:i + step] for i in range(0, len(pcm) - step + 1, step)]
    flags = [bool(vad.is_speech(f)) for f in fr]
    return dict(status="OK", engine=name, frames=len(flags), speech_frames=sum(flags), speech=any(flags), flags=flags[:600])
def voice_respond(b):
    V = _mod("voice")
    if not V: return _need(V, "voice")
    pcm = _pcm(b)
    return V.respond(pcm, b.get("history")) if pcm else C.hold("нет pcm_b64")

# ---------- studio ----------
def studio_photo(b):
    S = _mod("studio")
    return S.photo(b.get("prompt", ""), int(b.get("w", 1024)), int(b.get("h", 1024)), b.get("seed")) if S else _need(S, "studio")
def studio_video(b):
    S = _mod("studio")
    return S.video(b.get("prompt", ""), b.get("seed")) if S else _need(S, "studio")
def studio_write(b):
    S = _mod("studio")
    if not S: return _need(S, "studio")
    return S.write(b.get("brief", ""), b.get("kind", "статья"), int(b.get("words", 600)), int(b.get("rounds", 2)))

# ---------- legal ----------
_corp = {}
def corpus(jur):
    L = _mod("legal")
    if not L: return None
    k = (jur, int(time.time() // 60))      # кэш на минуту: корпус индексируется при создании
    if k not in _corp: _corp.clear(); _corp[k] = L.Corpus(jur)
    return _corp[k]
def _jur(b): return b.get("jur") if b.get("jur") in ("ru", "es") else "ru"
def legal_search(b):
    c = corpus(_jur(b))
    if c is None: return _need(None, "legal")
    L = _mod("legal")
    if not c.N: return C.hold("корпус %s пуст: загрузить нормы в state/legal_corpus/%s/ (HOLD:corpus)" % (c.jur, c.jur), hits=[], disclaimer=L.DISCLAIMER)
    return dict(status="OK", jur=c.jur, hits=c.search(b.get("q", ""), int(b.get("k", 5))), disclaimer=L.DISCLAIMER)
def legal_case(b):
    L = _mod("legal")
    if not L: return _need(L, "legal")
    return L.asylum_check(b.get("facts", ""), corpus("es"), corpus("ru"))
def legal_oar(b):
    L = _mod("legal")
    return L.oar_dossier(b.get("facts", ""), b.get("lang", "ru")) if L else _need(L, "legal")
def legal_guard(b):
    L = _mod("legal")
    if not L: return _need(L, "legal")
    g = L.guard(b.get("text", ""), corpus(_jur(b)))
    if g.get("unverified") and g.get("status") == "OK": g["status"] = "FLAGGED"   # legal.guard считает статус до подстановки: выравниваем в обёртке
    return g

# ---------- sensorium / persona ----------
def sensorium(b):
    Sn = _mod("sensorium")
    if not Sn: return _need(Sn, "sensorium")
    emo = Sn.emotion(b.get("text", "")); p = Sn.update(Sn.load(), emo)
    try: Sn.save(p)
    except Exception: pass
    return dict(status="OK", emotion=emo, persona=p, style=Sn.style(p), mood=Sn.pad_mood(p.get("pad")) if p.get("pad") else None)
def persona(b=None):
    Sn = _mod("sensorium")
    if not Sn: return _need(Sn, "sensorium")
    p = Sn.load(); return dict(status="OK", persona=p, style=Sn.style(p))
def persona_initiative(b):
    Sn = _mod("sensorium")
    if not Sn: return _need(Sn, "sensorium")
    p = Sn.load(); items = Sn.initiative(p, b.get("open_tasks") or [])
    if items:
        try: Sn.save(p)
        except Exception: pass
    return dict(status="OK", items=items)

# ---------- media ----------
_jobs = {"j": None}
def _media_backend(profile, prompt):
    """ComfyUI :8500 для image; ACE-Step — HOLD (сервера нет). None => HOLD:server-live. Бэкенд тяжёлое только по живому серверу."""
    M = _mod("media_orch")
    spec = M.PROFILES.get(profile, {})
    if spec.get("engine") != "comfy" or not spec.get("port"): return None
    import urllib.request
    try: urllib.request.urlopen("http://127.0.0.1:%d/system_stats" % spec["port"], timeout=2).read()
    except Exception: return None
    S = _mod("studio"); r = S.photo(prompt) if S else None
    if not isinstance(r, dict) or r.get("status") == "HOLD": return None
    return dict(final=json.dumps(r, ensure_ascii=False, sort_keys=True).encode())   # манифест выходов ComfyUI
def media_submit(b):
    M = _mod("media_orch")
    if not M: return _need(M, "media_orch")
    if _jobs["j"] is None: _jobs["j"] = M.MediaJobs()
    prof = b.get("profile", "flux_q4_0")
    if prof not in M.PROFILES: return C.hold("неизвестный профиль %s" % prof, profiles=list(M.PROFILES))
    if not b.get("request_id"): return C.hold("нужен request_id (идемпотентность)")
    return _jobs["j"].submit(b["request_id"], b.get("project", "default"), prof, b.get("prompt", ""), _media_backend, b.get("deadline_s"))
def media_get(q):
    M = _mod("media_orch")
    if not M: return _need(M, "media_orch")
    if _jobs["j"] is None: _jobs["j"] = M.MediaJobs()
    r = _jobs["j"].get(q.get("request_id", [""])[0], q.get("project", ["default"])[0])
    return r or C.hold("нет такого задания")
def media_profiles():
    M = _mod("media_orch")
    return dict(status="OK", profiles=M.PROFILES) if M else _need(M, "media_orch")

# ---------- health ----------
def _st(ok, why=None, **kw): return dict(state="ready" if ok else "HOLD", **({} if ok else {"why": why}), **kw)
def studios_status():
    """Компактно и без тяжёлого: что готово/HOLD. Ничего не запускает и не грузит веса."""
    out = {}
    S = _mod("studio"); V = _mod("voice")
    try:
        ps = S.photo_status(); fx = ps.get("flux")
        out["flux"] = _st(bool(fx and not fx["missing"]), ps.get("hold") if not (fx and not fx["missing"]) else None, kind=(fx or {}).get("kind"))
        out["comfyui"] = _st(bool(ps.get("comfy_up")), "ComfyUI :%d не отвечает%s" % (C.port("comfy"), "" if ps.get("comfy_dir") else " (нет main.py: setup_comfy.sh)"))
    except Exception as e:
        out["flux"] = _st(False, "studio: %s" % str(e)[:80]); out["comfyui"] = _st(False, "studio недоступен")
    try:
        g = V.gigaam_status(); out["gigaam"] = _st(g.get("status") == "OK", g.get("reason"))
        pm = glob.glob(C.ROOT + "/models/**/ru_RU*.onnx", recursive=True)
        out["piper"] = _st(bool(C.have("piper") and pm), "нет piper-бинаря или ru_RU*.onnx" if not (C.have("piper") and pm) else None)
        import cascade
        out["whisper"] = _st(bool(cascade._up(C.port("whisper"))), "whisper-сервер :%d не отвечает" % C.port("whisper"))
    except Exception as e:
        for k in ("gigaam", "piper", "whisper"): out[k] = _st(False, "voice: %s" % str(e)[:80])
    leg = {}
    for j in ("ru", "es"):
        try: c = corpus(j); leg[j] = c.N if c else 0
        except Exception: leg[j] = 0
    out["legal_corpus"] = dict(state="ready" if all(leg.values()) else "HOLD", chunks=leg, **({} if all(leg.values()) else {"why": "корпус пуст: " + ",".join(k for k, v in leg.items() if not v) + " (HOLD:corpus)"}))
    out["training"] = dict(state="GATED" if not C.train_ok() else "OPEN", why="state/TRAIN_OK нет — обучение не запускается" if not C.train_ok() else None)
    return out
def health():
    st = studios_status(); hold_n = [k for k, v in st.items() if v["state"] in ("HOLD",)]
    return dict(ok=True, service="studii", port=PORT, ts=time.time(), ready=[k for k, v in st.items() if v["state"] == "ready"], hold=hold_n, studios=st,
                routes=sorted(ROUTES_POST) + sorted(ROUTES_GET))

ROUTES_POST = {"/voice/stt": voice_stt, "/voice/tts": voice_tts, "/voice/vad": voice_vad, "/voice/respond": voice_respond,
               "/studio/photo": studio_photo, "/studio/video": studio_video, "/studio/write": studio_write,
               "/legal/search": legal_search, "/legal/case": legal_case, "/legal/oar": legal_oar, "/legal/guard": legal_guard,
               "/sensorium": sensorium, "/persona": persona, "/persona/initiative": persona_initiative, "/media/submit": media_submit}
ROUTES_GET = {"/health": None, "/persona": None, "/media/get": None, "/media/profiles": None}

def dispatch_post(path, body):
    """(код, ответ). Ban ДО обработчика; исключение обработчика -> HOLD, не 500."""
    fn = ROUTES_POST.get(path)
    if not fn: return 404, {"error": "not found"}
    g = guard_all(body)
    if g: return 200, g
    try: return 200, fn(body)
    except Exception as e:
        C.trace("service", dict(route=path, err=str(e)[:160])); return 200, C.hold("%s: ошибка модуля: %s" % (path, str(e)[:120]))

class H(BaseHTTPRequestHandler):
    def _j(self, o, code=200):
        b = json.dumps(o, ensure_ascii=False, default=str).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def log_message(self, *a): pass
    def do_GET(self):
        u = urlparse(self.path); q = parse_qs(u.query)
        try:
            if u.path == "/health": return self._j(health())
            if u.path == "/persona": return self._j(persona())
            if u.path == "/media/profiles": return self._j(media_profiles())
            if u.path == "/media/get": return self._j(media_get(q))
        except Exception as e: return self._j(C.hold("%s: %s" % (u.path, str(e)[:120])))
        self._j({"error": "not found"}, 404)
    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length") or 0); b = json.loads(self.rfile.read(n) or b"{}")
            if not isinstance(b, dict): raise ValueError
        except Exception: return self._j({"error": "bad json"}, 400)
        try:
            code, o = dispatch_post(urlparse(self.path).path, b); self._j(o, code)
        except (BrokenPipeError, ConnectionResetError): return

def serve(host=None, port=None):
    return ThreadingHTTPServer((host or HOST, port or PORT), H)
if __name__ == "__main__":
    serve().serve_forever()    # обучение не трогаем; TRAIN_OK не создаём
