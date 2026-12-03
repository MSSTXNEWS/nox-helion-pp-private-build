# -*- coding: utf-8 -*-
"""Архитектура каскада весов NOX (Кодер B). Только stdlib.
ТИРЫ: disk (постоянно на диске) | stream_ram (stream_ok, нет на диске: тянется в /dev/shm по вызову, TTL-выгрузка models53.sweep, после ребута снова из интернета)
      | warm_gpu (генераторы рисование/звук: на видеокарту ПО ТРЕБОВАНИЮ, вытесняют советников, после генерации выгрузка).
Аренда GPU: state/gpu_lease.json {holder,kind,ts,ttl}. Советники/каскад обязаны проверять gpu_busy() и уступать.
Вытеснение: env NOX_ADVISOR_EVICT_CMD (напр. остановка/слив советника), NOX_ADVISOR_RESUME_CMD — возврат. Нет cmd -> статус lease_only (честно: только метка).
Генератор без движка/весов -> HOLD с причиной. Порты: NOX_PORT_COMFY (draw), NOX_PORT_WHISPER (STT); веса по glob в models/.
CLI: python3 cascade.py registry|status|check <draw|sound>|release"""
import contextlib, glob, json, os, subprocess, sys, time, urllib.request
from common import ROOT, STATE, port, hold, trace
import models53
LEASE = STATE + "/gpu_lease.json"; REG = STATE + "/model_registry.json"; LEASE_TTL = int(os.environ.get("NOX_GPU_LEASE_TTL", "900"))
GEN = {  # kind -> (описание, порт-движок или None, glob весов)
    "draw":  ("рисование: ComfyUI + flux", "comfy", ["models/**/*flux*.safetensors", "models/**/*flux*.gguf", "models/**/*sdxl*.safetensors", "models/**/*.ckpt"]),
    "sound": ("звук: piper ru / kokoro en", None, ["models/**/ru_RU*.onnx", "models/**/kokoro*.onnx"]),
}
def _weights(kind):
    return [f for g in GEN[kind][2] for f in glob.glob(ROOT + "/" + g, recursive=True)]
def _up(p):
    import socket
    try: socket.create_connection(("127.0.0.1", p), timeout=1.5).close(); return True
    except Exception: return False
def check(kind):
    """None если генератор готов, иначе HOLD с причиной."""
    if kind not in GEN: return hold("неизвестный генератор: %s" % kind)
    eng = GEN[kind][1]
    if eng and not _up(port(eng)): return hold("%s: движок %s не отвечает (порт %d)" % (kind, eng, port(eng)))
    if not _weights(kind): return hold("%s: нет весов (%s) — докачка/setup, не выдумываем" % (kind, " | ".join(GEN[kind][2])))
    return None
def lease_info():
    try:
        d = json.load(open(LEASE))
        return d if time.time() - d["ts"] < d.get("ttl", LEASE_TTL) else None
    except Exception: return None
def gpu_busy(): return lease_info() is not None
def _cmd(var):
    c = os.environ.get(var)
    if not c: return None
    try: return subprocess.run(["bash", "-lc", c], capture_output=True, text=True, timeout=120).returncode == 0
    except Exception: return False
def acquire(kind):
    """-> dict(status=OK, evict=ok|lease_only|failed) либо HOLD."""
    h = check(kind)
    if h: return h
    cur = lease_info()
    if cur and cur.get("kind") != kind: return hold("GPU занят генератором %s" % cur.get("kind"))
    os.makedirs(STATE, exist_ok=True)
    json.dump(dict(holder=os.getpid(), kind=kind, ts=time.time(), ttl=LEASE_TTL), open(LEASE, "w"))
    ev = _cmd("NOX_ADVISOR_EVICT_CMD"); evs = "lease_only" if ev is None else ("ok" if ev else "failed")
    trace("cascade", dict(ev="acquire", kind=kind, evict=evs)); return dict(status="OK", evict=evs)
def release(kind=None):
    try: os.remove(LEASE)
    except FileNotFoundError: pass
    if kind == "draw" and _up(port("comfy")):  # реальный API ComfyUI: выгрузить модели из VRAM
        try: urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:%d/free" % port("comfy"), data=json.dumps({"unload_models": True, "free_memory": True}).encode(), headers={"Content-Type": "application/json"}), timeout=10)
        except Exception: pass
    _cmd("NOX_ADVISOR_RESUME_CMD"); trace("cascade", dict(ev="release", kind=kind))
@contextlib.contextmanager
def gpu(kind):
    """with cascade.gpu('draw') as g: if g['status']!='OK' -> HOLD; иначе генерация; на выходе выгрузка."""
    g = acquire(kind)
    try: yield g
    finally:
        if g.get("status") == "OK": release(kind)
def registry(write=True):
    """Что держать на диске vs стримить: disk | stream_ram (при ребуте снова из сети) | disk+stream; плюс генераторы."""
    rows = []
    for e in models53.load():
        od = models53.present(e); so = bool(e.get("stream_ok"))
        tier = "disk" if od and not so else "disk+stream" if od else "stream_ram" if so else "disk_missing"
        rows.append(dict(name=e["name"], tier=tier, on_disk=od, stream_ok=so, repo=e.get("repo"), role=e.get("role", "")))
    reg = dict(ts=time.time(), models=rows, generators={k: dict(desc=v[0], ready=check(k) is None, hold=(check(k) or {}).get("reason")) for k, v in GEN.items()},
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
    else: print(json.dumps(dict(lease=lease_info(), gen={k: (check(k) or "OK") for k in GEN}), ensure_ascii=False, indent=1))
