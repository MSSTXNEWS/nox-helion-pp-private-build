# -*- coding: utf-8 -*-
"""#18 Загрузчик корпуса: legal_corpus_seed/{ru,es}/*.txt|md -> state/legal_corpus/{ru,es}/, метка источника, BM25-индекс.
Черновик для адвоката; нормы только из корпуса. CLI: python3 legal_ingest.py [--dir SEED] [--reset] [--query "текст" --jur es]"""
import argparse, glob, hashlib, json, os, re, shutil, sys, time
from common import STATE, trace
import legal
SEED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "legal_corpus_seed")
SRC_RE = re.compile(r"^#\s*source:\s*(.+)$", re.I | re.M)
def ingest(seed=SEED, corpus=None, reset=False):
    corpus = corpus or legal.CORPUS; rep = dict(status="OK", added=[], skipped=[], disclaimer=legal.DISCLAIMER)
    for jur in ("ru", "es"):
        dst = f"{corpus}/{jur}"
        if reset: shutil.rmtree(dst, ignore_errors=True)
        os.makedirs(dst, exist_ok=True)
        mf = f"{dst}/_sources.json"
        try: man = json.load(open(mf, encoding="utf-8"))
        except Exception: man = {}
        for f in sorted(glob.glob(f"{seed}/{jur}/**/*", recursive=True)):
            b = os.path.basename(f)
            if not (os.path.isfile(f) and f.lower().endswith((".txt", ".md"))) or b.upper().startswith("README"): continue
            t = open(f, encoding="utf-8", errors="ignore").read()
            if len(t.strip()) < 40: rep["skipped"].append(f"{jur}/{b}: пусто"); continue
            m = SRC_RE.search(t)
            if legal.STUB in t: rep.setdefault("stubs", []).append(f"{jur}/{b}")
            man[b] = dict(source=(m.group(1).strip() if m else "не указан (добавьте '# source: ...')"), sha1=hashlib.sha1(t.encode()).hexdigest(), ts=int(time.time()))
            shutil.copyfile(f, f"{dst}/{b}"); rep["added"].append(f"{jur}/{b}")
        json.dump(man, open(mf, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for jur in ("ru", "es"):
        c = legal.Corpus(jur); rep[jur] = dict(chunks=c.N)
        if c.N == 0: rep[jur]["hold"] = f"корпус {jur} пуст: положить тексты норм в legal_corpus_seed/{jur}/ — без них нормы не подтверждаются"
    if not rep["added"] or all(rep[j]["chunks"] == 0 for j in ("ru", "es")): rep["status"] = "HOLD"   # заглушки не считаются
    trace("legal", dict(kind="ingest", added=len(rep["added"])))
    return rep
if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--dir", default=SEED); a.add_argument("--reset", action="store_true")
    a.add_argument("--query"); a.add_argument("--jur", default="ru"); x = a.parse_args()
    r = ingest(x.dir, reset=x.reset); print(json.dumps(r, ensure_ascii=False, indent=1))
    if x.query:
        for h in legal.Corpus(x.jur).search(x.query): print(h["score"], h["src"], h["text"][:120].replace("\n", " "))
