"""nox_selfheal: health of programs/ports/disk/GPU/lease; restarts with exponential pause; auto-release of BLK-K1 by evidence.
Whitelist actions only: supervisorctl restart <program in managed set>. Never touches NEVER_TOUCH. Never creates STOP."""
import json, os
from .common import *

NAME = "nox_selfheal"
CFG = os.path.join(HEAL, "selfheal_config.json")
STATE_F = os.path.join(HEAL, "selfheal_state.json")
DEFAULT = {"managed": [], "max_restarts_per_hour": 4, "base_pause_s": 30, "max_pause_s": 1800, "interval_s": 30}

def cfg():
    c = dict(DEFAULT); c.update(jload(CFG, {}) or {}); return c

def sup_status():
    rc, o = sh(["supervisorctl", "status"], 20); res = {}
    for l in o.splitlines():
        p = l.split()
        if len(p) >= 2: res[p[0]] = p[1]
    return res

def run_check(ch):
    """Whitelisted evidence checks only (no arbitrary shell)."""
    t = ch.get("type")
    if t == "file_exists": return os.path.exists(ch["path"]), ch["path"]
    if t == "file_absent": return not os.path.exists(ch["path"]), ch["path"]
    if t == "port_health":
        st, _ = http(f"http://127.0.0.1:{int(ch['port'])}{ch.get('path','/health')}", timeout=4); return st == 200, f"http {st}"
    if t == "supervisor_state":
        s = sup_status().get(ch["program"]); return s == ch.get("state", "RUNNING"), f"{ch['program']}={s}"
    if t == "disk_free_gib":
        r = reserves(); return (r["ssd_free_gib"] or 0) >= float(ch["min"]), f"free={r['ssd_free_gib']}"
    if t == "json_field":
        v = jload(ch["path"], {})
        for k in ch["field"].split("."): v = v.get(k) if isinstance(v, dict) else None
        return v == ch["equals"], f"{ch['field']}={v}"
    if t == "file_min_size":
        try: sz = os.path.getsize(ch["path"])
        except OSError: return False, "missing"
        return sz >= int(ch["min_bytes"]), f"size={sz}"
    return False, f"unknown check type {t}"

def process_blockers(st):
    """blockers.json: [{id,title,class:AUTO|OWNER,check:{...},need_ok:2}]. OWNER/HOLD class never auto-released."""
    bl = jload(os.path.join(HEAL, "blockers.json"), []) or []
    state = st.setdefault("blockers", {})
    for b in bl:
        s = state.setdefault(b["id"], {"status": "OPEN", "ok_streak": 0})
        if b.get("class") != "AUTO" or s["status"] == "RESOLVED": continue
        ok, ev = run_check(b["check"])
        s["ok_streak"] = s["ok_streak"] + 1 if ok else 0; s["last_evidence"] = ev; s["last_check"] = iso()
        if s["ok_streak"] >= int(b.get("need_ok", 2)):
            s.update(status="RESOLVED", resolved_at=iso()); journal(NAME, "blocker_resolved", id=b["id"], evidence=ev, check=b["check"])

def tick():
    c = cfg(); st = jload(STATE_F, {}) or {}
    rs = st.setdefault("restarts", {}); t0 = now()
    problems = [(p, s) for p, s in sup_status().items() if s in ("FATAL", "BACKOFF", "EXITED", "UNKNOWN") and p in c["managed"] and p not in NEVER_TOUCH]
    for prog, s in problems:
        r = rs.setdefault(prog, {"times": [], "next_ok": 0})
        r["times"] = [t for t in r["times"] if t0 - t < 3600]
        if t0 < r["next_ok"]: continue
        if len(r["times"]) >= c["max_restarts_per_hour"]:
            journal(NAME, "restart_budget_exhausted", prog=prog, state=s); r["next_ok"] = t0 + 3600; continue
        if not reserves()["ok"] and prog.startswith(("cascade_", "runtime_", "llama")):
            journal(NAME, "restart_skipped_reserves", prog=prog); continue
        rc, o = sh(["supervisorctl", "restart", prog], 90)
        r["times"].append(t0); r["next_ok"] = t0 + min(c["max_pause_s"], c["base_pause_s"] * 2 ** (len(r["times"]) - 1))
        journal(NAME, "restart", prog=prog, was=s, rc=rc, out=o[-200:])
    rsv = reserves()
    if not rsv["ok"]: journal(NAME, "reserve_breach", **rsv)
    l1 = jload(os.path.join(STATE, "gpu_lease.json")); l2 = os.path.exists(os.path.join(STATE, "admission", "gpu0.0.lock"))
    if bool(l1) and not l2: journal(NAME, "gpu_owner_mismatch", gpu_lease=bool(l1), admission_lock=l2)
    process_blockers(st)
    st["last"] = {"ts": iso(), "problems": problems, "reserves": rsv}
    atomic_write(STATE_F, json.dumps(st, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    run_service(NAME, tick, cfg()["interval_s"])
