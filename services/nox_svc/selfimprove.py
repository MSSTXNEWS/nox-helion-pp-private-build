"""nox_selfimprove: finds recurring errors in the journal, writes proposals, tests code proposals on a COPY (py_compile),
applies to NOX only via gate: AUTO only for bounded 'tunable' edits of white-listed config (backup + auto-rollback if metrics worsen);
everything else = proposal for owner. Quarantine/rollback exist BEFORE the improvement loop (E-032). No load tests."""
import json, os, shutil, collections
from .common import *
NAME = "nox_selfimprove"; PD = os.path.join(STATE, "selfimprove")
TUNABLES = {os.path.join(HEAL, "selfheal_config.json"): {"interval_s": (15, 120), "base_pause_s": (10, 300), "max_restarts_per_hour": (2, 8)}}

def metrics():
    c = collections.Counter(f"{x.get('svc')}:{x.get('kind')}" for x in journal_tail(2000))
    return {"errors": sum(v for k, v in c.items() if k.endswith(":error")), "restarts": c.get("nox_selfheal:restart", 0),
            "breaches": c.get("nox_selfheal:reserve_breach", 0), "top": c.most_common(8)}

def find_problems(m):
    props = []
    if m["restarts"] >= 6:
        props.append({"kind": "tunable", "file": list(TUNABLES)[0], "key": "base_pause_s", "to": 120, "why": f"{m['restarts']} restarts"})
    if m["errors"] >= 10:
        props.append({"kind": "owner", "title": "recurring service errors", "evidence": m["top"]})
    return props

def apply_tunable(p):
    f, k, to = p["file"], p["key"], p["to"]; lim = TUNABLES.get(f, {}).get(k)
    if not lim or not (lim[0] <= to <= lim[1]): return False, "outside whitelist/bounds"
    d = jload(f, {}); old = d.get(k); bk = f + f".bak_{int(now())}"
    if os.path.exists(f): shutil.copy2(f, bk)
    else: atomic_write(bk, "{}")
    d[k] = to; atomic_write(f, json.dumps(d, indent=1)); return True, {"old": old, "backup": bk}

def tick():
    os.makedirs(PD, exist_ok=True); m = metrics(); pend_p = os.path.join(PD, "pending_eval.json"); pending = jload(pend_p)
    if pending and now() - pending["ts"] > 900:
        worse = m["errors"] > pending["before"]["errors"] + 2 or m["breaches"] > pending["before"]["breaches"]
        if worse: shutil.copy2(pending["backup"], pending["file"]); journal(NAME, "auto_rollback", file=pending["file"], before=pending["before"], after=m)
        else: journal(NAME, "tunable_kept", file=pending["file"], before=pending["before"], after=m)
        os.remove(pend_p); pending = None
    for p in find_problems(m):
        atomic_write(os.path.join(PD, f"proposal_{int(now())}_{p['kind']}.json"), json.dumps({**p, "metrics_before": m, "ts": iso()}, ensure_ascii=False, indent=1))
        if p["kind"] == "tunable" and not pending:
            ok, info = apply_tunable(p)
            if ok:
                atomic_write(pend_p, json.dumps({"ts": now(), "file": p["file"], "backup": info["backup"], "before": m})); pending = True
                journal(NAME, "tunable_applied", file=p["file"], key=p["key"], to=p["to"], **info)
        else: journal(NAME, "proposal_for_owner", why=p.get("why") or p.get("title"))
    inbox = os.path.join(PD, "proposals_in")
    for fn in (sorted(os.listdir(inbox)) if os.path.isdir(inbox) else []):
        if fn.endswith(".py"):
            rc, _ = sh(["python3", "-m", "py_compile", os.path.join(inbox, fn)], 30); journal(NAME, "proposal_tested", file=fn, compiled=rc == 0)
    heartbeat(NAME, state="ok", errors=m["errors"], restarts=m["restarts"])

if __name__ == "__main__":
    run_service(NAME, tick, 300)
