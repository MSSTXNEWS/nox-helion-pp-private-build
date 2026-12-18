"""nox_organism_core.common — paths, STOP, atomic IO, telemetry helpers. stdlib only.
Функциональные сигналы; код не заявляет сознание или переживания."""
import json, os, time, shutil, subprocess, hashlib, math

RES = {"vram_gb": 3.0, "ram_gb": 10.0, "ssd_gib": 22.0}   # reserves, never cross
YIELD_S = 2.0                                              # chat has priority: hooks <= 2 s
MSK = 3 * 3600


def now(): return time.time()
def iso(t=None): return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now() if t is None else t))
def clamp(x, lo=0.0, hi=1.0):
    if x is None or x != x: raise ValueError("NaN/None rejected")
    return max(lo, min(hi, float(x)))


class Paths:
    def __init__(self, root=None):
        self.root = root or os.environ.get("NOX_ROOT", "/workspace/nox")
        self.stop = os.environ.get("NOX_STOP_FILE", os.path.join(self.root, "channel", "STOP"))
        self.state = os.path.join(self.root, "state")
        self.org = os.path.join(self.root, "soul")   # contract: /workspace/nox/soul/
        self.heal = os.path.join(self.state, "selfheal")
    def o(self, name): return os.path.join(self.org, name)


def stop_active(p): return os.path.exists(p.stop)

def mode(p):
    """MODE file: diagnose (default) | apply. Anything else -> diagnose."""
    try:
        m = open(p.o("MODE")).read().strip().lower()
    except Exception:
        m = "diagnose"
    return m if m in ("diagnose", "apply") else "diagnose"

def atomic_write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.tmp{os.getpid()}"
    with open(tmp, "w", encoding="utf8") as f: f.write(text)
    os.replace(tmp, path)

def jload(path, default=None):
    try:
        with open(path, encoding="utf8") as f: return json.load(f)
    except Exception: return default

def jappend(path, rec):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf8") as f: f.write(json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n")

def jtail(path, n=200, maxbytes=400000):
    try:
        with open(path, "rb") as f:
            f.seek(0, 2); sz = f.tell(); f.seek(max(0, sz - maxbytes))
            lines = f.read().decode("utf8", "ignore").splitlines()[-n:]
    except Exception: return []
    out = []
    for l in lines:
        try: out.append(json.loads(l))
        except Exception: pass
    return out

def sha256(s):
    return hashlib.sha256(s if isinstance(s, bytes) else s.encode("utf8")).hexdigest()

def canon(o): return json.dumps(o, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

def sh(cmd, timeout=6):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode, r.stdout
    except Exception as e: return 127, str(e)

def reserves(p):
    """Real measurements only; unavailable -> None (never invented)."""
    r = {"vram_free_gb": None, "ram_free_gb": None, "ssd_free_gib": None}
    rc, o = sh(["nvidia-smi", "--query-gpu=memory.used,memory.total", "--format=csv,noheader,nounits"])
    try:
        if rc == 0:
            r["vram_free_gb"] = round(sum(float(l.split(",")[1]) - float(l.split(",")[0]) for l in o.strip().splitlines()) / 1024, 2)
    except Exception: pass
    try:
        mi = {l.split(":")[0]: int(l.split()[1]) for l in open("/proc/meminfo")}
        r["ram_free_gb"] = round(mi["MemAvailable"] / 1048576, 2)
    except Exception: pass
    try: r["ssd_free_gib"] = round(shutil.disk_usage(p.root if os.path.isdir(p.root) else "/").free / 2**30, 1)
    except Exception: pass
    r["ok"] = all(v is None or v >= RES[k] for k, v in (("vram_gb", r["vram_free_gb"]), ("ram_gb", r["ram_free_gb"]), ("ssd_gib", r["ssd_free_gib"])))
    return r

def chat_busy(p, window=30):
    for f in (os.path.join(p.state, "chat_active"), os.path.join(p.root, "logs", "web_chat.log")):
        try:
            if now() - os.path.getmtime(f) < window: return True
        except Exception: pass
    return False

def msk_phase(t=None):
    """Circadian phase in Moscow time. Sleep window 02:00-06:00."""
    h = time.gmtime((now() if t is None else t) + MSK).tm_hour
    if 2 <= h < 6: return "ночь_сон"
    if 6 <= h < 12: return "утро"
    if 12 <= h < 18: return "день"
    if 18 <= h < 24: return "вечер"
    return "ночь"
