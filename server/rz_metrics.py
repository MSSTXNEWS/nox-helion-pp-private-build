#!/usr/bin/env python3
"""Только чтение показателей → web/site/rz/metrics.json раз в 5 с. Остановить: touch /workspace/nox/web/site/rz/metrics.stop"""
import fcntl, glob, json, os, shutil, subprocess, sys, time, urllib.request
R = "/workspace/nox"; OUT = R + "/web/site/rz/metrics.json"
lk = open("/tmp/rz_metrics.lock", "w")
try: fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
except OSError: sys.exit(0)
os.nice(19); prev = None; models = {}; n = 0
def cpu():
    v = list(map(int, open("/proc/stat").readline().split()[1:9])); return sum(v), v[3] + v[4]
while not os.path.exists(R + "/web/site/rz/metrics.stop"):
    d = {"ts": int(time.time())}
    try:
        g = subprocess.run(["nvidia-smi", "--query-gpu=utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw", "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=5).stdout.split("\n")[0].split(",")
        d.update(gpu=float(g[0]), vram=float(g[1]) / 1024, vram_t=float(g[2]) / 1024, temp=float(g[3]), power=float(g[4]))
    except Exception: pass
    c = cpu()
    if prev and c[0] > prev[0]: d["cpu"] = round(100 * (1 - (c[1] - prev[1]) / (c[0] - prev[0])), 1)
    prev = c; d["load"] = os.getloadavg()[0]
    m = {l.split(":")[0]: int(l.split()[1]) for l in open("/proc/meminfo")}
    d["ram"] = (m["MemTotal"] - m["MemAvailable"]) / 1048576; d["ram_t"] = m["MemTotal"] / 1048576
    u = shutil.disk_usage(R); d["disk"] = u.used / 2**30; d["disk_t"] = u.total / 2**30
    d["queue"] = len(glob.glob(R + "/staging/queue/*")); d["drafts"] = len(glob.glob(R + "/staging/drafts/[!_]*.py"))
    if n % 12 == 0:
        for p in (8104, 8122, 5930, 6020, 8190):
            try: urllib.request.urlopen(f"http://127.0.0.1:{p}/v1/models", timeout=2); models[str(p)] = True
            except Exception: models[str(p)] = False
    d["models"] = models; n += 1
    with open(OUT + ".tmp", "w") as f: json.dump(d, f)
    os.replace(OUT + ".tmp", OUT); time.sleep(5)
