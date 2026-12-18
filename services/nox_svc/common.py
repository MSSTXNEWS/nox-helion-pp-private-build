"""Shared base: STOP switch, journal, heartbeat, backoff loop, reserves, safe subprocess/http. stdlib only."""
import json, os, shutil, signal, subprocess, sys, time, urllib.request, urllib.error, traceback

ROOT = os.environ.get("NOX_ROOT", "/workspace/nox")
STOP_FILE = os.environ.get("NOX_STOP_FILE", os.path.join(ROOT, "channel", "STOP"))
STATE = os.path.join(ROOT, "state")
HEAL = os.path.join(STATE, "selfheal")
RES = {"vram_gb": 3.0, "ram_gb": 10.0, "ssd_gib": 22.0}   # reserves; never cross
NEVER_TOUCH = {"nox_drive_channel", "nox_control_poll", "supervisord", "cron", "caddy", "instance_portal"}
_stop = False

def now(): return time.time()
def iso(t=None): return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t or now()))
def stop_active(): return os.path.exists(STOP_FILE)

def atomic_write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.tmp{os.getpid()}"
    with open(tmp, "w") as f: f.write(text)
    os.replace(tmp, path)

def jload(path, default=None):
    try:
        with open(path) as f: return json.load(f)
    except Exception: return default

def journal(svc, kind, **kw):
    """Append-only thought/action journal. One JSON line per event."""
    rec = {"ts": iso(), "svc": svc, "kind": kind, **kw}
    os.makedirs(HEAL, exist_ok=True)
    with open(os.path.join(HEAL, "journal.jsonl"), "a") as f: f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec

def journal_tail(n=200):
    p = os.path.join(HEAL, "journal.jsonl")
    try:
        with open(p, "rb") as f:
            f.seek(0, 2); sz = f.tell(); f.seek(max(0, sz - 200000)); lines = f.read().decode("utf8", "ignore").splitlines()[-n:]
        out = []
        for l in lines:
            try: out.append(json.loads(l))
            except Exception: pass
        return out
    except Exception: return []

def sh(cmd, timeout=20):
    """argv list only (no shell). Returns (rc, out)."""
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, (p.stdout + p.stderr)[-4000:]
    except Exception as e: return 127, str(e)

def http(url, data=None, timeout=5, headers=None):
    """Loopback only. Returns (status, body_text)."""
    if not url.startswith(("http://127.0.0.1", "http://localhost")): return 0, "non-loopback refused"
    req = urllib.request.Request(url, data=json.dumps(data).encode() if data is not None else None,
                                 headers={"Content-Type": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r: return r.status, r.read().decode("utf8", "ignore")
    except urllib.error.HTTPError as e: return e.code, str(e)
    except Exception as e: return 0, str(e)

def reserves():
    r = {}
    rc, o = sh(["nvidia-smi", "--query-gpu=memory.used,memory.total", "--format=csv,noheader,nounits"], 8)
    try:
        free = 0
        for l in o.strip().splitlines():
            u, t = [float(x) for x in l.split(",")]; free += t - u
        r["vram_free_gb"] = round(free / 1024, 2)
    except Exception: r["vram_free_gb"] = None
    try:
        mi = {l.split(":")[0]: int(l.split()[1]) for l in open("/proc/meminfo")}
        r["ram_free_gb"] = round(mi["MemAvailable"] / 1048576, 2)
    except Exception: r["ram_free_gb"] = None
    try: r["ssd_free_gib"] = round(shutil.disk_usage(ROOT if os.path.isdir(ROOT) else "/").free / 2**30, 1)
    except Exception: r["ssd_free_gib"] = None
    r["ok"] = all(v is None or v >= RES[k] for k, v in (("vram_gb", r["vram_free_gb"]), ("ram_gb", r["ram_free_gb"]), ("ssd_gib", r["ssd_free_gib"])))
    return r

def chat_busy(window=30):
    """Chat has priority: background model calls skip when chat was active recently."""
    for p in (os.path.join(STATE, "chat_active"), os.path.join(ROOT, "logs", "web_chat.log")):
        try:
            if now() - os.path.getmtime(p) < window: return True
        except Exception: pass
    return False

def role_call(role, messages, max_tokens=400, timeout=120, temperature=0.2):
    """Call :8200 role proxy. Refuses when STOP, chat busy or reserves broken."""
    if stop_active(): return None, "STOP"
    if chat_busy(): return None, "chat_busy"
    if not reserves()["ok"]: return None, "reserves"
    st, body = http("http://127.0.0.1:8200/v1/chat/completions",
                    {"model": role, "messages": messages, "max_tokens": max_tokens, "temperature": temperature}, timeout)
    if st != 200: return None, f"http_{st}"
    try: return json.loads(body)["choices"][0]["message"]["content"], "ok"
    except Exception as e: return None, f"parse:{e}"

def heartbeat(name, **kw):
    atomic_write(os.path.join(HEAL, f"hb_{name}.json"), json.dumps({"ts": now(), "iso": iso(), "pid": os.getpid(), **kw}))

def health(name, max_age=300):
    d = jload(os.path.join(HEAL, f"hb_{name}.json"))
    return bool(d) and now() - d["ts"] < max_age

def run_service(name, tick, interval=30, max_backoff=600):
    """STOP file present -> idle (no actions); removed -> resumes by itself.
    Exceptions -> exponential pause. SIGTERM -> clean exit. --health / --once flags."""
    global _stop
    def _term(*a):
        global _stop
        _stop = True
    signal.signal(signal.SIGTERM, _term)
    if "--health" in sys.argv: sys.exit(0 if health(name, max(interval * 4, 120)) else 1)
    once = "--once" in sys.argv
    fails = 0
    journal(name, "start", pid=os.getpid())
    while not _stop:
        try:
            if stop_active(): heartbeat(name, state="stopped_by_STOP")
            else:
                tick(); heartbeat(name, state="ok"); fails = 0
        except Exception as e:
            fails += 1; journal(name, "error", err=repr(e)[:300], tb=traceback.format_exc()[-600:], fails=fails)
            heartbeat(name, state="error", fails=fails)
        if once: break
        wait = min(max_backoff, interval * (2 ** min(fails, 6))) if fails else interval
        t0 = now()
        while not _stop and now() - t0 < wait: time.sleep(1)
    journal(name, "exit")
