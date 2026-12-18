"""nox_absorb: idempotent pipeline absorbing knowledge files into RAG/memory M0-M7 (NOT weight training).
queue dir state/absorb/queue/*.md|txt|json -> chunks -> POST to mem service (:MEM_URL) if up; ledger by sha256 => idempotent; completeness check."""
import hashlib, json, os
from .common import *
NAME = "nox_absorb"; AD = os.path.join(STATE, "absorb"); LEDGER = os.path.join(AD, "ledger.json")
MEM_URL = os.environ.get("NOX_MEM_URL", "http://127.0.0.1:8300/ingest")  # overridden by bootstrap from REGISTRY

def chunks(t, n=1200):
    for i in range(0, len(t), n): yield t[i:i + n]

def tick():
    q = os.path.join(AD, "queue"); os.makedirs(q, exist_ok=True); led = jload(LEDGER, {}); done = 0
    for fn in sorted(os.listdir(q))[:20]:
        p = os.path.join(q, fn)
        if not os.path.isfile(p) or not fn.endswith((".md", ".txt", ".json")): continue
        raw = open(p, "rb").read(); h = hashlib.sha256(raw).hexdigest()
        if led.get(h, {}).get("complete"): os.replace(p, os.path.join(AD, "done_" + fn)); continue
        cs = list(chunks(raw.decode("utf8", "ignore"))); ok = 0
        for i, c in enumerate(cs):
            st, _ = http(MEM_URL, {"id": f"{h[:12]}:{i}", "layer": "M2", "text": c, "source": fn}, 15); ok += st == 200
        led[h] = {"file": fn, "chunks": len(cs), "ok": ok, "complete": ok == len(cs), "ts": iso()}
        if led[h]["complete"]: os.replace(p, os.path.join(AD, "done_" + fn)); done += 1
        else: journal(NAME, "incomplete", file=fn, ok=ok, of=len(cs))
    atomic_write(LEDGER, json.dumps(led, indent=1)); heartbeat(NAME, state="ok", absorbed=done, ledger=len(led))

if __name__ == "__main__":
    run_service(NAME, tick, 120)
