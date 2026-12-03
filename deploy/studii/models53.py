# -*- coding: utf-8 -*-
"""#21 Докачка 53 моделей + интеграция stream_loader.
status(): что на диске / чего нет / что stream_ok (грузится в /dev/shm по вызову).
stream(name): путь к модели в RAM через deploy/stream_loader.sh; sweep(): TTL-очистка /dev/shm.
CLI: python3 models53.py status|missing|stream <name>|sweep"""
import glob, json, os, re, shutil, subprocess, sys, time
from pathlib import Path
from common import ROOT, STATE, trace
MAP = [p for p in (ROOT + "/deploy/model_map.json", STATE + "/model_map.json",
                   os.path.join(os.path.dirname(__file__), "..", "model_map.json")) if os.path.exists(p)]
SHM = "/dev/shm/nox"; TTL = int(os.environ.get("NOX_SHM_TTL", "1800")); MARGIN_GB = 8
def load():
    if not MAP:
        return []
    with open(MAP[0], encoding="utf-8") as source:
        return json.load(source)
WEIGHT_FORMATS = {".gguf", ".safetensors", ".bin", ".onnx"}
SHARD = re.compile(r"(.+)-(\d+)-of-(\d+)(\.[^.]+)$", re.I)


def weight_state(entry):
    """Inventory only. A nonempty set can still be truncated or incompatible."""
    path = Path(ROOT) / entry["path"]
    files = list(path.rglob("*")) if path.is_dir() else [path]
    weights = {f for f in files if f.suffix.lower() in WEIGHT_FORMATS and f.is_file()}
    indices = [f for f in files if f.name.endswith((".safetensors.index.json", ".bin.index.json"))]
    if not weights:
        return "INCOMPLETE" if indices else "MISSING"
    groups = {}
    for f in weights:
        try:
            if f.stat().st_size == 0:
                return "INCOMPLETE"
        except OSError:
            return "INCOMPLETE"
        shard = SHARD.fullmatch(f.name)
        if shard:
            prefix, number, total, extension = shard.groups()
            number, total = int(number), int(total)
            if not 1 <= number <= total:
                return "INCOMPLETE"
            groups.setdefault((f.parent, prefix, extension, total), set()).add(number)
    if any(len(parts) != key[-1] for key, parts in groups.items()):
        return "INCOMPLETE"
    for index in indices:
        try:
            manifest = json.loads(index.read_text(encoding="utf-8"))
            mapping = manifest["weight_map"]
            if not isinstance(mapping, dict) or not mapping:
                return "INCOMPLETE"
            for name in set(mapping.values()):
                if not isinstance(name, str) or Path(name).is_absolute() or ".." in Path(name).parts:
                    return "INCOMPLETE"
                if index.parent / name not in weights:
                    return "INCOMPLETE"
        except (OSError, ValueError, KeyError, TypeError):
            return "INCOMPLETE"
    return "DETECTED_UNVERIFIED"


def present(e):
    return weight_state(e) == "DETECTED_UNVERIFIED"


def status():
    rows = []
    for entry in load():
        state = weight_state(entry)
        rows.append(dict(name=entry["name"], on_disk=state == "DETECTED_UNVERIFIED",
                         weight_state=state, verified=False, ready=False,
                         stream_ok=bool(entry.get("stream_ok")), role=entry.get("role", "")))
    return rows
def missing(stream_only=False):
    return [r["name"] for r in status() if not r["on_disk"] and (r["stream_ok"] or not stream_only)]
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
        for r in s: print(r["weight_state"] + "  " + r["name"] + ("  [stream]" if r["stream_ok"] else ""))
    elif c == "missing": print("\n".join(missing()))
    elif c == "stream": print(stream(sys.argv[2]) or "HOLD: не stream_ok/нет в карте/ошибка")
    elif c == "sweep": print(sweep())
