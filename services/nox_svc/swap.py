"""nox_swap: VRAM-aware swapper policy daemon. Decides which models stay HOT / get evicted; protects chat model and reserves.
Executes only via accel/nox_swap_policy (llama-swap on :8290, models >=:8300). Writes plan to state/swap/plan.json; applies only with state/swap/APPLY file."""
import json, os, sys
from .common import *
NAME = "nox_swap"; SD = os.path.join(STATE, "swap")

def load_policy():
    p = jload(os.path.join(SD, "policy.json"), {"gpu_gb": 48, "models": []}); return p

def plan(p, free_gb):
    """Greedy: chat_priority first, then HOT, then WARM by size; total must fit gpu_gb - reserve."""
    budget = p["gpu_gb"] - RES["vram_gb"]; keep, evict = [], []
    order = sorted(p["models"], key=lambda m: (not m.get("chat_priority"), {"HOT": 0, "WARM": 1, "COLD": 2}.get(m.get("tier"), 3), m["size_gb"]))
    for m in order:
        if m.get("tier") != "COLD" and m["size_gb"] <= budget: keep.append(m["name"]); budget -= m["size_gb"]
        else: evict.append(m["name"])
    return {"keep": keep, "evict": evict, "budget_left_gb": round(budget, 2), "free_vram_gb": free_gb}

def tick():
    p = load_policy(); r = reserves(); pl = plan(p, r["vram_free_gb"])
    atomic_write(os.path.join(SD, "plan.json"), json.dumps({"ts": iso(), **pl}, indent=1))
    if os.path.exists(os.path.join(SD, "APPLY")) and not chat_busy(10):
        for n in pl["evict"]:
            m = next((x for x in p["models"] if x["name"] == n), {})
            if m.get("chat_priority") or m.get("port") is None: continue
            st, _ = http(f"http://127.0.0.1:8290/unload?model={n}", timeout=10); journal(NAME, "unload", model=n, http=st)
    heartbeat(NAME, state="ok", **pl)

if __name__ == "__main__":
    run_service(NAME, tick, 60)
