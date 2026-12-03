# -*- coding: utf-8 -*-
"""#12 «NOX видит свои задачи»: читает state/nox_work.json.
Форматы (оба поддержаны):
  master.sh шаг H:        {ts, kod_nox[], zadachi_done[], zadachi_open[]}
  nox_manager_loop.py:    {ts, kod[], done[], open[]}
Пути относительны NOX_ROOT. Файла нет -> status 'HOLD:no-work-file' (ничего не выдумываем)."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, STATE

def load(path=None):
    p = path or os.environ.get("NOX_WORK_FILE", STATE + "/nox_work.json")
    try:
        w = json.load(open(p, encoding="utf-8"))
    except Exception:
        return {"status": "HOLD:no-work-file", "path": p, "code": [], "done": [], "open": [], "ts": None}
    g = lambda *ks: next((w[k] for k in ks if isinstance(w.get(k), list)), [])
    return {"status": "ok", "path": p, "ts": w.get("ts"), "age_s": int(time.time() - w["ts"]) if w.get("ts") else None,
            "code": g("kod_nox", "kod"), "done": g("zadachi_done", "done"), "open": g("zadachi_open", "open")}

def _peek(rel, n=400):
    p = os.path.join(ROOT, rel)
    try:
        return open(p, encoding="utf-8", errors="ignore").read(n)
    except Exception:
        return None

def view(limit=50, detail=False):
    w = load()
    out = {"status": w["status"], "ts": w["ts"], "age_s": w.get("age_s"),
           "counts": {"code": len(w["code"]), "done": len(w["done"]), "open": len(w["open"])},
           "open": w["open"][:limit], "code": w["code"][:limit]}
    if detail:
        out["open_peek"] = {r: _peek(r) for r in w["open"][:10]}
    return out

if __name__ == "__main__":
    v = view(detail="-d" in sys.argv)
    print(json.dumps(v, ensure_ascii=False, indent=1))
