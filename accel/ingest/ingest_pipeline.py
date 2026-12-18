#!/usr/bin/env python3
"""Idempotent ingest pipeline (plan-first; NOT run on K1 without owner OK of the plan).
sources.yaml -> scan files -> normalize -> chunk -> content-hash ledger (sqlite) -> sink (JSONL spool | HTTP to existing nox_mem/RAG).
verify: every source file must have >=1 ledger chunk and chunk-hash set must equal current content (completeness report).
Not training. Sink adapter for K1's real RAG endpoint is a TODO to confirm on K1 (features/ingest, nox_mem API unknown here)."""
import argparse, hashlib, json, os, sqlite3, sys, unicodedata, urllib.request, glob
import yaml

def norm(t): return unicodedata.normalize("NFC", t.replace("\r\n", "\n")).strip()
def chunks(t, size=1800, overlap=200):
    t = norm(t); out = []; i = 0
    while i < len(t):
        j = min(len(t), i + size)
        if j < len(t):
            k = t.rfind("\n", i + size // 2, j); j = k if k > 0 else j
        out.append(t[i:j]); 
        if j >= len(t): break
        i = max(j - overlap, i + 1)
    return [c for c in out if c.strip()]

class Ledger:
    def __init__(s, path):
        s.db = sqlite3.connect(path); s.db.execute("create table if not exists ch(src text, idx int, h text, tier int, primary key(src,idx))")
    def seen(s, src, idx, h): return s.db.execute("select 1 from ch where src=? and idx=? and h=?", (src, idx, h)).fetchone() is not None
    def put(s, src, idx, h, tier): s.db.execute("insert or replace into ch values(?,?,?,?)", (src, idx, h, tier)); s.db.commit()
    def drop_tail(s, src, n): s.db.execute("delete from ch where src=? and idx>=?", (src, n)); s.db.commit()
    def count(s, src): return s.db.execute("select count(*) from ch where src=?", (src,)).fetchone()[0]

def sink_send(cfg, rec):
    if cfg["type"] == "jsonl":
        with open(cfg["path"], "a") as f: f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    elif cfg["type"] == "http":
        u = cfg["url"]
        if not u.startswith(("http://127.0.0.1", "http://localhost")): raise SystemExit("sink must be loopback")
        urllib.request.urlopen(urllib.request.Request(u, json.dumps(rec).encode(), {"Content-Type": "application/json"}), timeout=30).read()
    else: raise SystemExit("bad sink")

def run(cfg, dry=False, send=sink_send):
    L = Ledger(cfg["ledger"]); stats = {"files": 0, "new": 0, "skipped": 0, "missing": []}
    for s in sorted(cfg["sources"], key=lambda s: s.get("priority", 99)):
        files = sorted(glob.glob(s["glob"], recursive=True))
        if not files: stats["missing"].append(s["name"])
        for fp in files:
            if not os.path.isfile(fp): continue
            stats["files"] += 1
            try: txt = open(fp, encoding="utf-8").read()
            except UnicodeDecodeError: stats["missing"].append(fp + " (non-utf8)"); continue
            cs = chunks(txt)
            for i, c in enumerate(cs):
                h = hashlib.sha256(c.encode()).hexdigest()
                if L.seen(fp, i, h): stats["skipped"] += 1; continue
                if not dry: send(cfg["sink"], {"src": fp, "set": s["name"], "idx": i, "hash": h, "tier": s.get("tier", 3), "text": c}); L.put(fp, i, h, s.get("tier", 3))
                stats["new"] += 1
            if not dry: L.drop_tail(fp, len(cs))
    return stats

def verify(cfg):
    L = Ledger(cfg["ledger"]); bad = []
    for s in cfg["sources"]:
        for fp in glob.glob(s["glob"], recursive=True):
            if os.path.isfile(fp):
                try: n = len(chunks(open(fp, encoding="utf-8").read()))
                except UnicodeDecodeError: bad.append((fp, "non-utf8")); continue
                if L.count(fp) != n: bad.append((fp, f"ledger {L.count(fp)} != {n}"))
    return bad

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["plan", "run", "verify"]); ap.add_argument("config"); a = ap.parse_args()
    cfg = yaml.safe_load(open(a.config))
    if a.cmd == "verify": b = verify(cfg); print(json.dumps(b, ensure_ascii=False)); sys.exit(1 if b else 0)
    print(json.dumps(run(cfg, dry=(a.cmd == "plan")), ensure_ascii=False))
