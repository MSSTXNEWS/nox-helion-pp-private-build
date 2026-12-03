# -*- coding: utf-8 -*-
"""Архитектура каскада весов NOX (Кодер B). Только stdlib.
ТИРЫ: disk (постоянно на диске) | stream_ram (stream_ok, нет на диске: тянется в /dev/shm по вызову, TTL-выгрузка models53.sweep, после ребута снова из интернета)
      | warm_gpu (генераторы рисование/звук: на видеокарту ПО ТРЕБОВАНИЮ, вытесняют советников, после генерации выгрузка).
АРЕНДА GPU (контракт для мозга/советников/свода — см. README «Контракт GPU-аренды»): state/gpu_lease.json {holder,kind,phase,ts,ttl}.
  Генератор пишет аренду ПЕРВЫМ делом (до вытеснения) -> gpu_busy()=True сразу. Советник НЕ прерывает начатый запрос, но между шагами проверяет gpu_busy() и уступает.
  phase: evicting -> active -> unloading; аренда снимается только ПОСЛЕ выгрузки (ComfyUI /free, NOX_UNLOAD_CMD_<KIND>), затем NOX_ADVISOR_RESUME_CMD (возврат советников).
  Долгая генерация обновляет аренду через touch() (heartbeat); без heartbeat аренда протухает за NOX_GPU_LEASE_TTL (защита от зависшего владельца).
Вытеснение: env NOX_ADVISOR_EVICT_CMD (остановка/слив советника), NOX_ADVISOR_RESUME_CMD — возврат. Нет cmd -> evict=lease_only (честно: только метка, советники сами уступают по gpu_busy()).
Устройство звука: NOX_VOICE_DEVICE=cpu|gpu (по умолч. cpu). cpu -> аренда не нужна (evict=not_needed). draw всегда gpu.
Генератор без движка/весов -> HOLD с причиной. Порты: NOX_PORT_COMFY (draw), NOX_PORT_WHISPER (STT); веса по glob в models/. Три запрета проверяются в studio/voice ДО аренды (common.ban).
CLI: python3 cascade.py registry|status|check <draw|sound>|release"""
import contextlib, glob, json, os, subprocess, sys, threading, time, urllib.request
from common import ROOT, STATE, port, hold, trace
import models53
LEASE = STATE + "/gpu_lease.json"; REG = STATE + "/model_registry.json"; LEASE_TTL = int(os.environ.get("NOX_GPU_LEASE_TTL", "900"))
GEN = {  # kind -> (описание, порт-движок или None, glob весов)
    "draw":  ("рисование: ComfyUI + flux", "comfy", ["models/**/*flux*.safetensors", "models/**/*flux*.gguf", "models/**/*sdxl*.safetensors", "models/**/*.ckpt"]),
    "sound": ("звук: piper ru / kokoro en (TTS), whisper (STT)", None, ["models/**/ru_RU*.onnx", "models/**/kokoro*.onnx"]),
}
_mu = threading.RLock(); _held = {}   # kind -> глубина вложенных acquire в этом процессе (re-entrant: STT+TTS в одном диалоге не вытесняют дважды)
def device(kind):
    """gpu | cpu. draw всегда gpu; sound — по NOX_VOICE_DEVICE (cpu по умолчанию)."""
    if kind == "sound": return "gpu" if os.environ.get("NOX_VOICE_DEVICE", "cpu").strip().lower() == "gpu" else "cpu"
    return "gpu"
def _weights(kind):
    return [f for g in GEN[kind][2] for f in glob.glob(ROOT + "/" + g, recursive=True)]
def _up(p):
    import socket
    try: socket.create_connection(("127.0.0.1", p), timeout=1.5).close(); return True
    except Exception: return False
def check(kind, part=None):
    """None если генератор готов, иначе HOLD с причиной. part='stt' (для sound): готовность по whisper-серверу, а не по весам TTS."""
    if kind not in GEN: return hold("неизвестный генератор: %s" % kind)
    if kind == "sound" and part == "stt":
        return None if _up(port("whisper")) else hold("sound/stt: whisper-сервер не отвечает (порт %d)" % port("whisper"))
    eng = GEN[kind][1]
    if eng and not _up(port(eng)): return hold("%s: движок %s не отвечает (порт %d)" % (kind, eng, port(eng)))
    if not _weights(kind): return hold("%s: нет весов (%s) — докачка/setup, не выдумываем" % (kind, " | ".join(GEN[kind][2])))
    return None
def lease_info():
    try:
        with open(LEASE) as f: d = json.load(f)
        return d if time.time() - d["ts"] < d.get("ttl", LEASE_TTL) else None
    except Exception: return None
def gpu_busy():
    """Контракт для советников/свода/саморабoты: True = GPU арендован генератором, уступить между шагами (начатый запрос не рвать)."""
    return lease_info() is not None
def _write_lease(kind, phase):
    os.makedirs(STATE, exist_ok=True); tmp = LEASE + ".%d.tmp" % os.getpid()
    with open(tmp, "w") as f: json.dump(dict(holder=os.getpid(), kind=kind, phase=phase, ts=time.time(), ttl=LEASE_TTL), f)
    os.replace(tmp, LEASE)
def touch():
    """Heartbeat долгой генерации: продлить аренду, если она наша."""
    cur = lease_info()
    if cur and cur.get("holder") == os.getpid(): _write_lease(cur.get("kind"), cur.get("phase", "active"))
def _cmd(var):
    c = os.environ.get(var)
    if not c: return None
    try: return subprocess.run(["bash", "-lc", c], capture_output=True, text=True, timeout=120).returncode == 0
    except Exception: return False
def acquire(kind, part=None):
    """-> dict(status=OK, evict=ok|lease_only|failed|not_needed|reentrant, lease=bool) либо HOLD. Аренда пишется ДО вытеснения (приоритет генератора)."""
    h = check(kind, part)
    if h: return h
    if device(kind) == "cpu":
        trace("cascade", dict(ev="acquire", kind=kind, device="cpu", evict="not_needed")); return dict(status="OK", evict="not_needed", lease=False, device="cpu")
    with _mu:
        if _held.get(kind):
            _held[kind] += 1; touch(); return dict(status="OK", evict="reentrant", lease=True, device="gpu")
        cur = lease_info()
        if cur and cur.get("kind") != kind: return hold("GPU занят генератором %s" % cur.get("kind"))
        if cur and cur.get("holder") != os.getpid() and _alive(cur.get("holder")): return hold("GPU занят другим процессом %s (%s)" % (cur.get("holder"), kind))
        _held[kind] = 1; _write_lease(kind, "evicting")
    ev = _cmd("NOX_ADVISOR_EVICT_CMD"); evs = "lease_only" if ev is None else ("ok" if ev else "failed")
    _write_lease(kind, "active"); trace("cascade", dict(ev="acquire", kind=kind, evict=evs)); publish()
    return dict(status="OK", evict=evs, lease=True, device="gpu")
def _alive(pid):
    try: os.kill(int(pid), 0); return True
    except Exception: return False
def release(kind=None, force=False):
    """Выгрузка -> снятие аренды -> возврат советников. Вложенные acquire: выгрузка только на внешнем release. CLI release = force."""
    with _mu:
        if kind and not force and _held.get(kind, 0) > 1: _held[kind] -= 1; return
        if kind: _held.pop(kind, None)
    if not force and kind and device(kind) == "cpu": return
    cur = lease_info()
    if cur and cur.get("holder") == os.getpid(): _write_lease(cur.get("kind"), "unloading")
    k = kind or (cur or {}).get("kind")
    if k == "draw" and _up(port("comfy")):  # реальный API ComfyUI: выгрузить модели из VRAM
        try: urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:%d/free" % port("comfy"), data=json.dumps({"unload_models": True, "free_memory": True}).encode(), headers={"Content-Type": "application/json"}), timeout=10)
        except Exception: pass
    if k: _cmd("NOX_UNLOAD_CMD_" + k.upper())   # напр. убить piper/whisper-процесс, nvidia-smi --gpu-reset не нужен
    try: os.remove(LEASE)
    except FileNotFoundError: pass
    _cmd("NOX_ADVISOR_RESUME_CMD"); trace("cascade", dict(ev="release", kind=kind)); publish()
@contextlib.contextmanager
def gpu(kind, part=None):
    """with cascade.gpu('draw') as g: if g['status']!='OK' -> HOLD; иначе генерация; на выходе выгрузка (и при исключении)."""
    g = acquire(kind, part)
    try: yield g
    finally:
        if g.get("status") == "OK" and g.get("lease"): release(kind)
def gen_status(kind):
    """Строка реестра готовности генератора: модель, device, status ready|HOLD(причина)."""
    h = check(kind); w = _weights(kind); cur = lease_info()
    st = dict(kind=kind, desc=GEN[kind][0], model=os.path.basename(sorted(w)[0]) if w else None, weights=len(w), device=device(kind),
              status="ready" if h is None else "HOLD", ready=h is None, hold=(h or {}).get("reason"), busy=bool(cur and cur.get("kind") == kind))
    if kind == "sound": st["stt"] = "whisper:%d %s" % (port("whisper"), "up" if _up(port("whisper")) else "down")
    return st
def publish():
    """Лёгкое обновление блока generators+lease в state/model_registry.json (без пересчёта моделей)."""
    try:
        try: reg = json.load(open(REG))
        except Exception: return registry()
        reg["generators"] = {k: gen_status(k) for k in GEN}; reg["lease"] = lease_info(); reg["ts_gen"] = time.time()
        os.makedirs(STATE, exist_ok=True); json.dump(reg, open(REG, "w"), ensure_ascii=False, indent=1)
    except Exception: pass
def registry(write=True):
    """Что держать на диске vs стримить: disk | stream_ram (при ребуте снова из сети) | disk+stream; плюс генераторы."""
    rows = []
    for e in models53.load():
        od = models53.present(e); so = bool(e.get("stream_ok"))
        tier = "disk" if od and not so else "disk+stream" if od else "stream_ram" if so else "disk_missing"
        if not od and os.path.exists(STATE + "/vacated/%s.manifest.json" % e["name"]): tier = "vacated"   # вытеснен ради апгрейда, манифест+sha есть, vacate.py restore
        rows.append(dict(name=e["name"], tier=tier, on_disk=od, stream_ok=so, repo=e.get("repo"), role=e.get("role", "")))
    reg = dict(ts=time.time(), models=rows, generators={k: gen_status(k) for k in GEN}, lease=lease_info(),
               policy="disk: тяжёлые/ядро — постоянно; stream_ram: /dev/shm по вызову, TTL %ds (NOX_SHM_TTL), после ребута снова из HF; warm_gpu: генераторы по аренде state/gpu_lease.json" % models53.TTL)
    if write:
        os.makedirs(STATE, exist_ok=True); json.dump(reg, open(REG, "w"), ensure_ascii=False, indent=1)
    return reg
if __name__ == "__main__":
    c = sys.argv[1] if len(sys.argv) > 1 else "status"
    if c == "registry":
        r = registry(); from collections import Counter; print(dict(Counter(x["tier"] for x in r["models"])), r["generators"])
    elif c == "check": print(check(sys.argv[2]) or "OK")
    elif c == "release": release(sys.argv[2] if len(sys.argv) > 2 else None); print("released")
    else: print(json.dumps(dict(lease=lease_info(), gen={k: gen_status(k) for k in GEN}), ensure_ascii=False, indent=1))
