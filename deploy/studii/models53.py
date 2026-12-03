# -*- coding: utf-8 -*-
"""#21 Докачка 53 моделей + интеграция stream_loader.
status(): что на диске / чего нет / что stream_ok (грузится в /dev/shm по вызову).
stream(name): путь к модели в RAM через deploy/stream_loader.sh; sweep(): TTL-очистка /dev/shm.
CLI: python3 models53.py status|missing|priority|stream <name>|sweep"""
import glob, json, os, re, shutil, subprocess, sys, time
from common import ROOT, STATE, trace
MAP = [p for p in (ROOT + "/deploy/model_map.json", STATE + "/model_map.json",
                   os.path.join(os.path.dirname(__file__), "..", "model_map.json")) if os.path.exists(p)]
SHM = "/dev/shm/nox"; TTL = int(os.environ.get("NOX_SHM_TTL", "1800")); MARGIN_GB = 8
def load():
    return json.load(open(MAP[0])) if MAP else []
def present(e):
    d = e["path"] if e["path"].startswith("/") else ROOT + "/" + e["path"]
    return any(glob.glob(d + "/**/" + x, recursive=True) for x in ("*.gguf", "*.safetensors", "*.bin", "*.onnx"))
def status():
    m = load(); rows = []
    for e in m:
        rows.append(dict(name=e["name"], on_disk=present(e), vacated=os.path.exists(STATE + "/vacated/%s.manifest.json" % e["name"]), stream_ok=bool(e.get("stream_ok")), role=e.get("role", "")))
    return rows
def missing(stream_only=False):
    return [r["name"] for r in status() if not r["on_disk"] and not r["vacated"] and (r["stream_ok"] or not stream_only)]
_SZ = re.compile(r"(\d+(?:\.\d+)?)\s*([BbMm])(?![a-z])")
def size_hint(e):
    """Оценка размера в млрд параметров по name/repo (первое совпадение = общий размер; 35B-A3B -> 35). Нет -> 999 (в конец)."""
    for t in (e["name"], e.get("repo", "").split("/")[-1]):
        m = _SZ.search(t)
        if m: return float(m.group(1)) * (1 if m.group(2) in "Bb" else 0.001)
    if any(x in e["name"].lower() for x in ("tiny", "nano")): return 1.0
    if e.get("class") != "disk" or e["name"].startswith(("mt-", "kokoro", "silero")): return 0.5
    return 999.0
def priority(only_missing=True):
    """Порядок докачки: мелкие нано-модели первыми (по размеру), затем крупные; при равенстве stream_ok раньше. -> [name]"""
    es = [e for e in load() if not (only_missing and present(e))]
    return [e["name"] for e in sorted(es, key=lambda e: (size_hint(e), not e.get("stream_ok"), e["name"]))]
def free_gb(p="/workspace"):
    try: return shutil.disk_usage(p).free / 1e9
    except Exception: return -1
def stream(name):
    """Тянет stream_ok-модель в /dev/shm, возвращает путь или None. Не-stream модели не трогает."""
    e = next((x for x in load() if x["name"] == name), None)
    if not e: return None
    if not e.get("stream_ok"): return None
    sl = ROOT + "/deploy/stream_loader.sh"
    if not os.path.exists(sl): sl = os.path.join(os.path.dirname(__file__), "..", "stream_loader.sh")
    r = subprocess.run(["bash", sl, name], capture_output=True, text=True, timeout=3600)
    path = (r.stdout.strip().splitlines() or [""])[-1]
    if path: os.utime(os.path.dirname(path), None)
    trace("models", dict(ev="stream", name=name, path=path, ok=bool(path)))
    return path or None
def sweep(ttl=None):
    """Удаляет в /dev/shm/nox каталоги старше TTL (после использования stream-модели)."""
    ttl = TTL if ttl is None else ttl; gone = []
    for d in glob.glob(SHM + "/*"):
        try:
            if time.time() - os.path.getmtime(d) > ttl: shutil.rmtree(d); gone.append(os.path.basename(d))
        except Exception: pass
    if gone: trace("models", dict(ev="sweep", gone=gone))
    return gone
if __name__ == "__main__":
    c = sys.argv[1] if len(sys.argv) > 1 else "status"
    if c == "status":
        s = status(); print("моделей в карте: %d, на диске: %d, нет: %d; своб %.1f ГБ" % (len(s), sum(r["on_disk"] for r in s), sum(not r["on_disk"] for r in s), free_gb()))
        for r in s: print(("OK  " if r["on_disk"] else "VAC " if r["vacated"] else "--  ") + r["name"] + ("  [stream]" if r["stream_ok"] else ""))
    elif c == "missing": print("\n".join(missing()))
    elif c == "priority": print("\n".join(priority()))
    elif c == "stream": print(stream(sys.argv[2]) or "HOLD: не stream_ok/нет в карте/ошибка")
    elif c == "sweep": print(sweep())
