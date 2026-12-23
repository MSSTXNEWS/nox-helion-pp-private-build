#!/usr/bin/env python3
"""Бэкап только памяти NOX (без моделей из интернета и без секретов). Только читает; пишет в /workspace/nox/backups."""
import os, sys, sqlite3, tarfile, hashlib, shutil, tempfile, time, re, urllib.request
R = "/workspace/nox"; OUT = R + "/backups"; os.makedirs(OUT, mode=0o700, exist_ok=True)
NAME = "nox-memory-%s.tar.gz" % time.strftime("%Y%m%d-%H%M")
DBS = ["state/owner_knowledge/private.db", "state/memory/s03_unified_mind.sqlite", "state/memory/nox_memory.sqlite", "state/core/s03.db",
       "state/core/brain800.sqlite3", "state/core/v5_promises.sqlite3", "state/mind/gwt_blackboard.sqlite", "state/razum_memory.db",
       "state/vec/live.db", "state/lexicon.sqlite", "memory/seed_pc/nox_seed_memory.sqlite3"]
DIRS = ["state/memory", "state/soul", "brain/SOUL", "state/chat", "state/chat_learn", "state/chat_pairs", "state/gw_journal"]
SECRET = re.compile(r"(secret|token|passw|credential|\.env$|\.pem$|\.key$|id_rsa|rclone)", re.I)
DBX = re.compile(r"\.(db|sqlite|sqlite3)(-wal|-shm|-journal)?$")
tmp = tempfile.mkdtemp(dir=OUT); got, miss, seen = [], [], set()
for rel in DBS:  # согласованная копия живых баз через backup API
    src = os.path.join(R, rel)
    if not os.path.isfile(src): miss.append(rel); continue
    dst = os.path.join(tmp, rel); os.makedirs(os.path.dirname(dst), exist_ok=True)
    try:
        a = sqlite3.connect("file:%s?mode=ro" % src, uri=True, timeout=30); b = sqlite3.connect(dst)
        a.backup(b); ok = b.execute("PRAGMA quick_check").fetchone()[0]; b.close(); a.close(); got.append((rel, ok)); seen.add(rel)
    except Exception as e: miss.append(rel + " (" + str(e)[:60] + ")")
for d in DIRS:
    for base, _, files in os.walk(os.path.join(R, d)):
        for f in files:
            src = os.path.join(base, f); rel = os.path.relpath(src, R)
            if rel in seen or SECRET.search(rel) or DBX.search(f) or os.path.islink(src): continue
            dst = os.path.join(tmp, rel); os.makedirs(os.path.dirname(dst), exist_ok=True)
            try: shutil.copy2(src, dst); seen.add(rel)
            except OSError: miss.append(rel)
arc = os.path.join(OUT, NAME)
with tarfile.open(arc, "w:gz", compresslevel=6) as t: t.add(tmp, arcname="nox-memory")
shutil.rmtree(tmp); os.chmod(arc, 0o600)
h = hashlib.sha256()
with open(arc, "rb") as f:
    for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
size = os.path.getsize(arc)
print("ARCHIVE %s %.1fMB sha256=%s" % (arc, size / 1048576, h.hexdigest()))
print("DB", len(got), "bad:", [r for r, ok in got if ok != "ok"], "files", len(seen), "miss", miss[:8])
for port in (18765,):  # готовый канал PCLINK: PUT в NOX\BACKUPS на ПК владельца
    url = "http://127.0.0.1:%d/backups/" % port
    try:
        urllib.request.urlopen(url, timeout=8).read()
        with open(arc, "rb") as f:
            rq = urllib.request.Request(url + NAME, data=f, method="PUT", headers={"Content-Length": str(size)})
            print("PC PUT", urllib.request.urlopen(rq, timeout=1500).status, NAME)
    except Exception as e: print("PC not reachable:", str(e)[:160])
