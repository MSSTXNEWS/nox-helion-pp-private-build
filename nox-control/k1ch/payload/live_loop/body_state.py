#!/usr/bin/env python3
"""Снимок тела -> staging/live_loop/body_state.json. Только чтение системы; state/ не трогает."""
import json, os, shutil, subprocess, time
H = "/workspace/nox/staging/live_loop"

def gpu():
    try:
        r = subprocess.run(["nvidia-smi", "--query-gpu=utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw",
                            "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=10)
        if r.returncode:
            return None
        v = [x.strip() for x in r.stdout.splitlines()[0].split(",")]
        def f(x):
            try: return float(x)
            except ValueError: return None
        return dict(zip(("util_pct", "vram_used_mib", "vram_total_mib", "temp_c", "power_w"), map(f, v)))
    except (OSError, subprocess.TimeoutExpired, IndexError):
        return None

def disk(p):
    try:
        u = shutil.disk_usage(p)
        return {"total_gib": round(u.total / 2**30, 2), "free_gib": round(u.free / 2**30, 2)}
    except OSError:
        return None

def mem():
    try:
        m = {l.split(":")[0]: int(l.split()[1]) for l in open("/proc/meminfo")}
        return {"total_gib": round(m["MemTotal"] / 2**20, 2), "available_gib": round(m["MemAvailable"] / 2**20, 2)}
    except (OSError, KeyError, ValueError):
        return None

def snapshot():
    now = int(time.time())
    d = {"schema": "nox.staging.body_state.v1", "ts": now, "stale_after_s": 30,
         "gpu": gpu(), "disk_workspace": disk("/workspace"), "ram": mem(), "axes": None}
    d["unknown"] = [k for k in ("gpu", "disk_workspace", "ram", "axes") if d[k] is None]
    os.makedirs(H, exist_ok=True)
    t = H + "/body_state.json.new"
    with open(t, "w") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(t, H + "/body_state.json")
    return d

if __name__ == "__main__":
    print(json.dumps(snapshot(), ensure_ascii=False))
