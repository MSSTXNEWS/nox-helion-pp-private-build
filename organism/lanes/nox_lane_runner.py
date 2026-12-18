#!/usr/bin/env python3
"""nox_lane_runner — параллельные линии команд K1 (до 100 линий), дополнение к nox_drive_channel (тот НЕ трогается).
Источник: ветка claude/k1-inbox репозитория (публичный git, git fetch без кеша raw.githubusercontent), файлы nox-control/k1ch/lanes/lane_NNN.json = список команд
{"id","type":"safe|sh","cmd","timeout"}. Внутри линии — по порядку, между линиями — параллельно (NOX_LANE_WORKERS, по умолч. 6).
Те же правила, что у канала: STOP-файлы -> пауза; type=sh только при channel/EXEC_ENABLED; id ^[A-Za-z0-9_-]{1,40}$ и выполняется один раз (ledger); таймаут <=300 c;
safe — список разрешённых программ без shell. Результаты: channel/lane_res/res_<id>.json и Drive OUT/res_<id>.json (rclone, как у канала). Опрос каждые NOX_LANE_POLL (по умолч. 6) c.
Остановка: supervisorctl stop nox_lane_runner. Удаление: lane_install.sh --rollback."""
import json, os, pathlib, re, shlex, subprocess, sys, threading, time, socket
from concurrent.futures import ThreadPoolExecutor
BASE = pathlib.Path(os.environ.get("NOXCH_BASE", "/workspace/nox/channel"))
REPO = os.environ.get("NOX_LANE_REPO", "https://github.com/MSSTXNEWS/nox-helion-pp-private-build.git")
BR = os.environ.get("NOX_LANE_BRANCH", "claude/k1-inbox")
CLONE = pathlib.Path("/workspace/nox/state/lanes_repo")
REMOTE = os.environ.get("NOXCH_REMOTE", "k1drive:"); RC = os.environ.get("NOXCH_RCLONE", "rclone")
POLL = int(os.environ.get("NOX_LANE_POLL", "6")); WORKERS = int(os.environ.get("NOX_LANE_WORKERS", "6"))
STOPS = ["/run/nox/STOP", "/workspace/nox/STOP", str(BASE / "STOP")]
MAXOUT, MAXAGE, MAXT = 200_000, 900, 300
SAFE_PATHS = ("/workspace/nox", "/var/log", "/proc/meminfo", "/proc/loadavg", "/etc/supervisor")
SAFE = {"nvidia-smi", "df", "du", "ps", "ss", "ls", "cat", "tail", "head", "uptime", "hostname", "date", "free", "wc", "grep", "stat", "lsblk", "id", "pwd", "sha256sum", "supervisorctl", "curl"}
ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,40}$"); LANE_RE = re.compile(r"^lane_(\d{3})\.json$")
LOCK = threading.Lock(); BUSY = set()
def stopped(): return any(os.path.lexists(p) for p in STOPS)
def safe_check(argv):
    if not argv or argv[0] not in SAFE: return "PROGRAM_NOT_ALLOWED"
    if argv[0] == "supervisorctl" and argv[1:2] != ["status"]: return "SUPERVISORCTL_STATUS_ONLY"
    if argv[0] == "curl":
        bad = [x for x in argv[1:] if x.startswith("-") and x not in ("-s", "-S", "-m", "-I")]; urls = [x for x in argv[1:] if x.startswith("http")]
        if bad or not urls or not all(re.match(r"^http://127\.0\.0\.1[:/]", u) for u in urls): return "CURL_LOCALHOST_GET_ONLY"
    for x in argv[1:]:
        if ".." in x: return "DOTDOT_FORBIDDEN"
        if x.startswith("/") and not x.startswith(SAFE_PATHS): return "PATH_NOT_ALLOWED"
    return None
def run_cmd(m):
    t = min(int(m.get("timeout", 60)), MAXT)
    if m["type"] == "sh":
        if not (BASE / "EXEC_ENABLED").exists(): return 126, "", "EXEC_DISABLED"
        argv = ["bash", "-c", m["cmd"]]
    else:
        try: argv = shlex.split(m["cmd"])
        except ValueError as e: return 126, "", "PARSE:" + str(e)
        why = safe_check(argv)
        if why: return 126, "", why
    try:
        p = subprocess.run(argv, capture_output=True, timeout=t, stdin=subprocess.DEVNULL, start_new_session=True)
        return p.returncode, p.stdout.decode(errors="replace"), p.stderr.decode(errors="replace")
    except subprocess.TimeoutExpired: return 124, "", "TIMEOUT %ss" % t
    except Exception as e: return 127, "", repr(e)
def ledger():
    f = BASE / "lane_ledger.jsonl"
    return {json.loads(l)["id"] for l in f.read_text().splitlines() if l.strip()} if f.exists() else set()
def do_cmd(lane, m):
    cid = str(m.get("id", "")); res = {"ts": int(time.time()), "host": socket.gethostname(), "id": cid, "type": m.get("type"), "src": "lane", "lane": lane}
    try:
        if not ID_RE.match(cid) or m.get("type") not in ("safe", "sh") or not isinstance(m.get("cmd"), str): raise ValueError("BAD_COMMAND")
        if m.get("ts") and time.time() - float(m["ts"]) > MAXAGE: res.update(ok=False, rc=125, err="EXPIRED")
        elif stopped(): return
        else:
            t0 = time.time(); code, out, err = run_cmd(m)
            res.update(ok=code == 0, rc=code, out=out[-MAXOUT:], err=err[-20000:], ms=int((time.time() - t0) * 1000))
    except Exception as ex: res.update(ok=False, rc=125, err="BAD_COMMAND:" + repr(ex)[:200])
    with LOCK:
        with open(BASE / "lane_ledger.jsonl", "a") as f: f.write(json.dumps({"id": cid, "ts": res["ts"], "lane": lane}) + "\n")
    body = json.dumps(res, ensure_ascii=False).encode()
    (BASE / "lane_res").mkdir(parents=True, exist_ok=True); (BASE / "lane_res" / ("res_%s.json" % cid)).write_bytes(body)
    for k in range(3):
        try:
            if subprocess.run([RC, "rcat", REMOTE + "OUT/res_%s.json" % cid], input=body, capture_output=True, timeout=90).returncode == 0: break
        except Exception: pass
        time.sleep(5 * (k + 1))
def lane_job(lane, items):
    try:
        for m in items:
            if stopped(): return
            if isinstance(m, dict) and re.sub(r"[^A-Za-z0-9_-]", "", str(m.get("id", ""))) not in ledger(): do_cmd(lane, m)
    finally:
        with LOCK: BUSY.discard(lane)
def sync():
    g = lambda *a: subprocess.run(["git", "-C", str(CLONE), *a], capture_output=True, timeout=60)
    if not (CLONE / ".git").is_dir():
        subprocess.run(["rm", "-rf", str(CLONE)]); subprocess.run(["git", "clone", "-q", "--depth", "1", "--single-branch", "-b", BR, REPO, str(CLONE)], capture_output=True, timeout=180)
    r = g("fetch", "-q", "--depth", "1", "origin", BR)
    if r.returncode == 0: g("reset", "-q", "--hard", "FETCH_HEAD")
    return r.returncode == 0
def cycle(pool):
    if stopped() or not sync(): return
    d = CLONE / "nox-control" / "k1ch" / "lanes"; done = ledger()
    if not d.is_dir(): return
    for f in sorted(d.iterdir()):
        mm = LANE_RE.match(f.name)
        if not mm: continue
        lane = int(mm.group(1))
        if lane > 99: continue
        try: items = json.loads(f.read_text())
        except Exception: continue
        if not isinstance(items, list): continue
        todo = [m for m in items[:10] if isinstance(m, dict) and re.sub(r"[^A-Za-z0-9_-]", "", str(m.get("id", ""))) not in done]
        with LOCK:
            if not todo or lane in BUSY: continue
            BUSY.add(lane)
        pool.submit(lane_job, lane, todo)
def main():
    BASE.mkdir(parents=True, exist_ok=True); pool = ThreadPoolExecutor(max_workers=WORKERS); fails = 0
    while True:
        try: cycle(pool); fails = 0
        except Exception as e: fails += 1; print("cycle error:", repr(e), file=sys.stderr)
        (BASE / "lane_hb.json").write_text(json.dumps({"ts": int(time.time()), "busy": sorted(BUSY), "stop": stopped(), "workers": WORKERS}))
        time.sleep(min(120, POLL * (2 ** min(fails, 4))) if fails else POLL)
if __name__ == "__main__": main()
