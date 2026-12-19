#!/usr/bin/env python3
"""nox_governor_live — НАБЛЮДАТЕЛЬ загрузки (monitor-only). Регулятор воркеров уже есть: subagents/scaler.py
(USEFUL_UTILIZATION_TARGET_PCT=90 / CEILING=95, MAX_WORKERS=50). Этот сервис измеряет факт, пишет state/omni/governor_live.json.
Не создаёт STOP, не правит чужой код, не жжёт CPU. Конфиг: config/governor_live.json."""
import json, os, time, glob, subprocess, collections
R = os.environ.get("NOX_ROOT", "/workspace/nox")
CFG = R + "/config/governor_live.json"; OUT = R + "/state/omni/governor_live.json"
STOP = R + "/channel/STOP"; LOCK = R + "/state/chat_active.lock"
def cfg():
    d = {"target_pct": 90.0, "ceiling_pct": 95.0, "cycle_s": 5, "chat_window_s": 12,
         "temp_ladder_c": [78, 82, 85], "min_vram_gib": 3.0, "min_ram_gib": 10.0, "min_ssd_gib": 22.0, "window_s": 600}
    try: d.update(json.load(open(CFG)))
    except Exception: pass
    return d
def cpu_t():
    a = list(map(int, open("/proc/stat").readline().split()[1:9]))
    return sum(a), a[3] + a[4]
def mem():
    m = {l.split(":")[0]: int(l.split()[1]) for l in open("/proc/meminfo")}
    return m["MemTotal"] / 1048576, m["MemAvailable"] / 1048576
def gpu():
    try:
        o = subprocess.check_output(["nvidia-smi", "--query-gpu=memory.free,memory.total,temperature.gpu,utilization.gpu",
                                     "--format=csv,noheader,nounits"], text=True, timeout=3).splitlines()[0].split(",")
        f, t, tc, u = [float(x) for x in o]; return f / 1024, t / 1024, tc, u
    except Exception: return None, None, None, None
def chat_busy(w):
    try: return time.time() - os.stat(LOCK).st_mtime < w
    except Exception: return False
def scaler():
    out = {}
    for p in sorted(glob.glob(R + "/state/nox_subagents/*.json"))[:40]:
        b = os.path.basename(p)
        if "scaler" in b or "utiliz" in b or b.startswith("pool"):
            try: out[b] = json.load(open(p))
            except Exception: pass
    return out
def ladder(t, lad):
    if t is None: return 1.0
    return 0.0 if t >= lad[2] else 0.5 if t >= lad[1] else 0.8 if t >= lad[0] else 1.0
def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    hist = collections.deque(); pt, pi = cpu_t(); time.sleep(1)
    while True:
        c = cfg(); t, i = cpu_t(); cpu = 100.0 * (1 - (i - pi) / max(1, t - pt)); pt, pi = t, i
        mt, ma = mem(); ram_used = 100.0 * (1 - ma / mt)
        vf, vt, tc, gu = gpu(); ssd = os.statvfs(R); ssd_gib = ssd.f_bavail * ssd.f_frsize / 2**30
        now = time.time(); hist.append((now, cpu, ram_used, gu or 0.0, load := os.getloadavg()[0]))
        while hist and now - hist[0][0] > c["window_s"]: hist.popleft()
        n = len(hist); avg = lambda k: round(sum(h[k] for h in hist) / n, 1)
        res_ok = (vf is None or vf >= c["min_vram_gib"]) and ma >= c["min_ram_gib"] and ssd_gib >= c["min_ssd_gib"]
        f = ladder(tc, c["temp_ladder_c"]); tgt = c["target_pct"] * f
        st = {"ts": round(now, 1), "mode": "OBSERVE_ONLY", "cycle_s": c["cycle_s"], "target_pct": c["target_pct"],
              "ceiling_pct": c["ceiling_pct"], "thermal_factor": f, "effective_target_pct": round(tgt, 1),
              "cpu_pct": round(cpu, 1), "ram_used_pct": round(ram_used, 1), "load1": round(load, 2),
              "gpu_util_pct": gu, "vram_free_gib": None if vf is None else round(vf, 2), "temp_c": tc,
              "ram_avail_gib": round(ma, 1), "ssd_free_gib": round(ssd_gib, 1), "reserves_ok": res_ok,
              "chat_busy": chat_busy(c["chat_window_s"]), "stop_file": os.path.exists(STOP),
              "cpu_gap_to_target_pct": round(tgt - cpu, 1), "samples": n,
              "avg_window_s": c["window_s"], "avg_cpu_pct": avg(1), "avg_ram_used_pct": avg(2), "avg_gpu_util_pct": avg(3), "avg_load1": avg(4),
              "actuator": "subagents/scaler.py (существующий, USEFUL_UTILIZATION 90/95); swarm_100ch max_workers=6 захардкожен, swarm_247 однопоточный",
              "scaler_files": list(scaler().keys())}
        tmp = OUT + ".tmp"; json.dump(st, open(tmp, "w"), ensure_ascii=False); os.replace(tmp, OUT)
        time.sleep(c["cycle_s"])
main()
