#!/usr/bin/env python3
"""24/7 watchdog for the nox_own family only. Restarts them (max 3 per hour each), writes own/status.json. Honors STOP and PAUSE."""
import csv, json, os, subprocess, time
import nox_own as o
PY = o.ROOT + "/accel/venv/bin/python"; starts = {}
def alive(pat): return subprocess.run(["pgrep", "-f", pat], stdout=subprocess.DEVNULL).returncode == 0
def mine(s): return alive("^[^ ]*python[^ ]* ([^ ]*/)?" + s)
def start(name, cwd, args, log):
    h = [t for t in starts.get(name, []) if time.time() - t < 3600]
    if len(h) >= 3 or not os.path.exists(os.path.join(cwd, args[0])): return
    starts[name] = h + [time.time()]
    with open(os.path.join(cwd, log), "a") as f:
        subprocess.Popen([PY] + args, cwd=cwd, stdout=f, stderr=f, stdin=subprocess.DEVNULL, start_new_session=True, env={"PATH": os.environ.get("PATH", "")})
    print("START", name, int(time.time()), flush=True)
def pending():
    rows = csv.DictReader(open(o.READY + "/INSTALL.tsv", errors="replace"), delimiter="\t", quoting=csv.QUOTE_NONE)
    n = 0
    for r in rows:
        d = o.OWN + "/mod/" + r["repo"].replace("/", "__")
        if os.path.isdir(o.READY + "/repos/" + r["repo"].replace("/", "__")) and not os.path.exists(d + "/passport.json") and not os.path.exists(d + "/passport.json.first"): n += 1
    return n
while True:
    try:
        halted = os.path.lexists(o.ROOT + "/STOP") or os.path.exists(o.OWN + "/PAUSE")
        left = pending()
        if not halted:
            if not mine("nox_own[.]py serve$"): start("own", o.OWN, ["nox_own.py", "serve"], "serve.log")
            if not mine("nox_ready_bus[.]py$"): start("ready", o.READY, ["nox_ready_bus.py"], "bus.log")
            if not mine("nox_code_bus[.]py$"): start("code", o.ROOT + "/coder", ["nox_code_bus.py"], "bus.log")
            busy = mine("nox_own[.]py work$") or mine("nox_mine[.]py$") or mine("nox_retry[.]py$") or alive("^bash chain")
            if left and not mine("nox_own[.]py work$"): start("work", o.OWN, ["nox_own.py", "work"], "work.log")
            elif not busy and not left and not mine("nox_improve[.]py run$"): start("improve", o.OWN, ["nox_improve.py", "run"], "improve.log")
        json.dump({"at": int(time.time()), "halted": halted, "repos_left": left, "stats": o.stats(), "improve_running": mine("nox_improve[.]py run$")}, open(o.OWN + "/status.json", "w"))
    except Exception as e: print("ERROR", type(e).__name__, str(e)[:100], flush=True)
    time.sleep(120)
