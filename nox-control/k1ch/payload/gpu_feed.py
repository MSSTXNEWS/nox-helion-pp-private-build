#!/usr/bin/env python3
"""NOX gpu_feed: держит загрузку GPU в коридоре 90-95%, подавая задачи из staging/needs через selfloop.propose_from_need.
Только предложения (staging), живое не трогает. Реальные вызовы каскада, без имитации. Мин. 1 / макс. 8 вызовов одновременно.
Уходит в паузу при STOP-маяках. Один экземпляр (flock)."""
import fcntl, json, os, re, subprocess, sys, threading, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import selfloop as S

LO, HI, MAXW = float(os.environ.get("GF_LO", 90)), float(os.environ.get("GF_HI", 95)), int(os.environ.get("GF_MAX", 8))
cfg = S.Cfg(); S.ensure_dirs(cfg)
lk = open(cfg.p("gpu_feed.lock"), "w")
try:
    fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
except OSError:
    print("HOLD: gpu_feed уже запущен"); sys.exit(3)

def util():
    try:
        o = subprocess.run(["nvidia-smi", "--query-gpu=utilization.gpu", "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=10).stdout
        v = [float(x) for x in o.split() if x.strip()]
        return sum(v) / len(v) if v else None
    except Exception:  # noqa
        return None

inflight, lock, done_ids = 0, threading.Lock(), set()
stats = {"started": 0, "PASS": 0, "FAIL": 0, "HOLD": 0, "SKIP": 0}

def pending():
    out = []
    for fn in sorted(os.listdir(cfg.p("needs"))):
        pid = "P-" + re.sub(r"[^\w.-]", "_", fn[:-5])
        if fn.endswith(".json") and pid not in done_ids and not os.path.exists(cfg.p("proposals", pid + ".json")):
            out.append(fn)
    return out

def work(fn):
    global inflight
    try:
        pid, dec, det = S.propose_from_need(cfg, cfg.p("needs", fn))
        S.receipt(cfg, "propose", pid, dec, via="gpu_feed", **det)
        with lock: stats[dec] = stats.get(dec, 0) + 1
    except Exception as e:  # noqa
        with lock: stats["FAIL"] += 1
    finally:
        with lock: inflight -= 1

target, last_log = 2, 0
while True:
    if S.stop_beacons(cfg):
        time.sleep(30); continue
    u = util()
    if u is not None:
        if u < LO and target < MAXW: target += 1
        elif u > HI and target > 1: target -= 1
    todo = pending()
    if not todo:
        time.sleep(60); done_ids.clear(); continue
    with lock: room = target - inflight
    for fn in todo[:max(0, room)]:
        with lock: inflight += 1; stats["started"] += 1
        done_ids.add("P-" + re.sub(r"[^\w.-]", "_", fn[:-5]))
        threading.Thread(target=work, args=(fn,), daemon=True).start()
    if time.time() - last_log > 60:
        last_log = time.time()
        S.atomic_write(cfg.p("state", "gpu_feed.json"), json.dumps({"ts": S.now(), "util": u, "target": target, "inflight": inflight, "stats": stats, "queue_left": len(todo)}, ensure_ascii=False))
    time.sleep(15)
