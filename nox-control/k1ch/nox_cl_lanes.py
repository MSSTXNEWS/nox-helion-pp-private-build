#!/usr/bin/env python3
"""NOX CL-lanes: 10 параллельных линий, цикл 30 с, фазы i*3 с. Канал Claude<->K1.
Вход:  Drive IN/cl_<id>.json  и  git-ветка claude/k1-inbox: nox-control/k1ch/cl_inbox.json
Выход: Drive OUT/res_<id>.json (+OUT/hb_cl.json). Префикс id: cl-. Чужие cmd_*/gem*/k1w* не трогает.
Исполняет type=sh ТОЛЬКО пока есть EXEC_ENABLED; любой STOP - пауза. Один id - один раз. Не демон-убийца: защитный список ниже."""
import json, os, pathlib, re, socket, subprocess, sys, threading, time
BASE = pathlib.Path(os.environ.get("CL_BASE", "/workspace/nox/channel/cl")); BASE.mkdir(parents=True, exist_ok=True)
CH = pathlib.Path(os.environ.get("CL_CHAN", "/workspace/nox/channel"))
REMOTE = os.environ.get("CL_REMOTE", "k1drive:"); RC = os.environ.get("CL_RCLONE", "rclone")
REPO = os.environ.get("CL_REPO", "")            # локальный клон репозитория для git-линии; пусто = git-линия выключена
BRANCH, GFILE = "claude/k1-inbox", "nox-control/k1ch/cl_inbox.json"
N, PERIOD = int(os.environ.get("CL_LANES", "10")), 30
STOPS = ["/run/nox/STOP", "/workspace/nox/STOP", str(CH / "STOP")]
ID_RE = re.compile(r"^cl-[A-Za-z0-9_-]{1,50}$"); MAXAGE, MAXT, MAXOUT = 600, 300, 200_000
DENY = re.compile(r"(models/|cascade17|/secrets|warm/|EXEC_ENABLED|/STOP|supervisorctl\s+(stop|restart|remove)|\bkill(all)?\b|pkill|mkfs|dd\s+if=|shutdown|reboot|rm\s+-[a-z]*r[a-z]*\s+(/|~|\*|/workspace/nox/?)(\s|$))")
LK = threading.Lock(); LED = BASE / "ledger.jsonl"

def rc(*a, inp=None, t=90): return subprocess.run([RC, *a], input=inp, capture_output=True, timeout=t)
def stopped(): return any(os.path.lexists(p) for p in STOPS)
def seen():
    return {json.loads(l)["id"] for l in LED.read_text().splitlines() if l.strip()} if LED.exists() else set()
def claim(cid):
    with LK:
        if cid in seen(): return False
        with LED.open("a") as f: f.write(json.dumps({"id": cid, "ts": int(time.time())}) + "\n")
        return True
def run(m):
    if not (CH / "EXEC_ENABLED").exists(): return 126, "", "EXEC_DISABLED"
    if DENY.search(m["cmd"]): return 126, "", "DENYLIST"
    t = min(int(m.get("timeout", 60)), MAXT)
    try:
        p = subprocess.run(["bash", "-c", m["cmd"]], capture_output=True, timeout=t)
        return p.returncode, p.stdout.decode(errors="replace"), p.stderr.decode(errors="replace")
    except subprocess.TimeoutExpired: return 124, "", "TIMEOUT"
    except Exception as e: return 127, "", repr(e)
def handle(m, lane, src):
    cid = str(m.get("id", ""))
    if not ID_RE.match(cid) or m.get("type") != "sh" or not isinstance(m.get("cmd"), str): return
    if not claim(cid): return
    res = {"ts": int(time.time()), "host": socket.gethostname(), "id": cid, "lane": lane, "src": src}
    if m.get("ts") and time.time() - float(m["ts"]) > MAXAGE: res.update(ok=False, rc=125, err="EXPIRED")
    else:
        t0 = time.time(); c, o, e = run(m)
        res.update(ok=c == 0, rc=c, out=o[-MAXOUT:], err=e[-20000:], ms=int((time.time() - t0) * 1000))
    rc("rcat", REMOTE + "OUT/res_%s.json" % cid, inp=json.dumps(res, ensure_ascii=False).encode())
def poll_drive(lane):
    r = rc("lsjson", REMOTE + "IN")
    if r.returncode: return
    for e in sorted(json.loads(r.stdout or b"[]"), key=lambda e: e.get("ModTime", "")):
        n = e.get("Name", "")
        if n.startswith("cl_") and n.endswith(".json"):
            try: handle(json.loads(rc("cat", REMOTE + "IN/" + n).stdout), lane, "drive")
            except Exception: pass
def poll_git(lane):
    if not REPO: return
    g = ["git", "-C", REPO]
    if subprocess.run(g + ["fetch", "-q", "origin", BRANCH], capture_output=True, timeout=60).returncode: return
    s = subprocess.run(g + ["show", "origin/%s:%s" % (BRANCH, GFILE)], capture_output=True)
    if s.returncode: return
    for m in json.loads(s.stdout or b"[]")[:20]: handle(m, lane, "git")
def lane_loop(i):
    time.sleep(i * PERIOD / N)
    while True:
        t0 = time.time()
        if not stopped():
            try: (poll_drive if i % 2 == 0 or not REPO else poll_git)(i)   # чётные - Drive, нечётные - git (если задан REPO)
            except Exception as e: print("lane", i, repr(e), file=sys.stderr)
        time.sleep(max(1, PERIOD - (time.time() - t0)))
def hb():
    while True:
        d = {"ts": int(time.time()), "lanes": N, "period_s": PERIOD, "stop": stopped(), "exec": (CH / "EXEC_ENABLED").exists(), "git_lane": bool(REPO)}
        rc("rcat", REMOTE + "OUT/hb_cl.json", inp=json.dumps(d).encode()); time.sleep(60)
if __name__ == "__main__":
    for i in range(N): threading.Thread(target=lane_loop, args=(i,), daemon=True).start()
    hb()
