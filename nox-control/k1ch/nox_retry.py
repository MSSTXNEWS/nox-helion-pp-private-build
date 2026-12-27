#!/usr/bin/env python3
"""After the first passes finish, redo rejected modules with smaller inputs so prompt+answer fit one slot."""
import csv, json, os, re, subprocess, time
from concurrent.futures import ThreadPoolExecutor
import nox_own as o
def running(s): return subprocess.run(["pgrep", "-f", "^/workspace/nox/accel/venv/bin/python " + s], stdout=subprocess.DEVNULL).returncode == 0
while running("nox_own.py work") or running("nox_mine.py"): time.sleep(60)
bad = {p["id"]: p for p in o.passports() if p["status"].startswith("REJECTED")}
for i in bad:
    f = o.OWN + "/mod/" + i + "/passport.json"; os.replace(f, f + ".first")
real = o.ask
o.ask = lambda prompt: real(prompt[:8000] + ("\n>>>" if len(prompt) > 8000 else "") + "\nKeep the module under 200 lines and syntactically complete.")
rows = {r["repo"].replace("/", "__"): r for r in csv.DictReader(open(o.READY + "/INSTALL.tsv", errors="replace"), delimiter="\t", quoting=csv.QUOTE_NONE)}
with ThreadPoolExecutor(6) as ex: list(ex.map(o.one, [rows[i] for i in bad if i in rows]))
os.environ["NOX_CHUNK"] = "5000"
o.ask = real
import nox_mine  # redoes rejected owner files (their passports were set aside)
print("RETRY DONE", o.stats())
