#!/usr/bin/env python3
"""Pilot selector: <=50 tasks from state/task_admin/registry.json. Read-only. Output state/pilot/selected.json.
Rule: status open; has job_spec; no advisor wait; all dependencies done(with receipt); high rank/pareto/score. Waves 5/15/30."""
import json, os, sys
ROOT = os.environ.get("NOX_ROOT", "/workspace/nox")
REG = os.path.join(ROOT, "state/task_admin/registry.json")
OUT = os.path.join(ROOT, "state/pilot/selected.json")
N = int(os.environ.get("PILOT_N", "50"))
PST = os.environ.get("PILOT_STATUS", "open")   # "needs_advisor" = advisory-only pilot (hypotheses, registry untouched)
DONE = {"done", "DONE"}
def rows(d):
    if isinstance(d, dict):
        for k in ("tasks", "entries", "items", "registry", "data"):
            if isinstance(d.get(k), (list, dict)): return rows(d[k])
        return [dict(v, id=v.get("id", k)) if isinstance(v, dict) else {"id": k} for k, v in d.items()]
    return [x for x in d if isinstance(x, dict)]
def num(x):
    try: return float(x)
    except Exception: return 0.0
def has_receipt(t):
    r = t.get("operation_receipt")
    return bool(r) and (not isinstance(r, dict) or r.get("ok", True) is not False)
def main():
    reg = rows(json.load(open(REG)))
    byid = {str(t.get("id")): t for t in reg}
    def deps_ok(t):
        for d in (t.get("dependencies") or []):
            x = byid.get(str(d))
            if not x or str(x.get("status")) not in DONE or not has_receipt(x): return False
        return True
    cand, why = [], {"not_open": 0, "no_job_spec": 0, "advisor_wait": 0, "deps": 0}
    for t in reg:
        st = str(t.get("status", "")).lower()
        if st != PST: why["not_open"] += 1; continue
        if not t.get("job_spec"): why["no_job_spec"] += 1; continue
        if PST == "open" and (t.get("needs_advisor") or (t.get("advisor_pending"))): why["advisor_wait"] += 1; continue
        if not deps_ok(t): why["deps"] += 1; continue
        cand.append(t)
    key = lambda t: (-num(t.get("pareto")), -num(t.get("rank")), -num(t.get("score")), num(t.get("effort_min")) or 9e9)
    cand.sort(key=key)
    sel = [{"id": t["id"], "source": t.get("source"), "effort_min": t.get("effort_min"), "job_spec": t["job_spec"]} for t in cand[:N]]
    waves = [sel[:5], sel[5:20], sel[20:50]]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump({"n": len(sel), "candidates": len(cand), "excluded": why, "waves": waves}, open(OUT, "w"), ensure_ascii=False, indent=1)
    print(json.dumps({"selected": len(sel), "candidates": len(cand), "excluded": why, "registry": len(reg)}, ensure_ascii=False))
if __name__ == "__main__": main()
