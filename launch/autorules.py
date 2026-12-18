"""nox_autorules: AUTO self-repair rules with receipts + rollback info. MODE file state/autorules/MODE: diagnose (default: journal 'would_*' only) | apply.
Per-rule waves: state/autorules/waves.json {"apply":["R1","R2",...]} - only listed rules act. Never touches comm channels (nox_drive_channel, nox_control_poll), never creates STOP,
never deletes weights. Actions: supervisorctl stop/restart of named programs, pip install of manifest modules, log rotation. STOP file => idle."""
import json, os, glob, time
from .common import *
NAME = "nox_autorules"; AD = os.path.join(STATE, "autorules")
MANIFEST = ["msgpack", "zstandard"]; DEPENDENT = {"msgpack": "nox_svc_bus", "zstandard": "nox_svc_bus"}
KEEP_ONE = {"selfheal": "nox_svc_selfheal"}            # duplicates by keyword -> keep this one
FORBID = {"nox_model_manager"}                         # unexpected autostart -> stop + HOLD note (+ extra from state/autorules/forbid.json)
PORTS = {8104: "nox_cascade_draft_recovery", 8110: "nox_role_think", 8111: "nox_role_analyze", 8112: "nox_role_reflex", 8115: "nox_role_translate"}
OFFLIMITS = NEVER_TOUCH | {"nox_drive_channel", "nox_control_poll", "nox_web_chat_auth", "nox_web_chat_tunnel", "nox_web_chat_url"}
def mode(): return (open(os.path.join(AD, "MODE")).read().strip() if os.path.exists(os.path.join(AD, "MODE")) else "diagnose")
def enabled(r): return mode() == "apply" and r in (jload(os.path.join(AD, "waves.json"), {}) or {}).get("apply", [])
def receipt(rule, action, **kw):
    r = {"ts": iso(), "rule": rule, "action": action, "mode": mode(), **kw}
    with open(os.path.join(AD, "receipts.jsonl"), "a") as f: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    journal(NAME, action, rule=rule, **kw); return r
def sup():
    rc, o = sh(["supervisorctl", "status"], 20); return {l.split()[0]: l.split()[1] for l in o.splitlines() if len(l.split()) > 1}
def stop_prog(rule, p, why):
    if p in OFFLIMITS: return receipt(rule, "refused_offlimits", prog=p)
    if not enabled(rule): return receipt(rule, "would_stop", prog=p, why=why)
    rc, o = sh(["supervisorctl", "stop", p], 40); return receipt(rule, "stopped", prog=p, why=why, rc=rc, rollback=f"supervisorctl start {p}")
def tick():
    os.makedirs(AD, exist_ok=True); S = sup()
    # R1 missing python modules -> install, restart dependent
    for m in MANIFEST:
        rc, _ = sh(["python3", "-c", f"import {m}"], 20)
        if rc != 0:
            if not enabled("R1"): receipt("R1", "would_install", module=m); continue
            pk = glob.glob("/workspace/nox/pkg/*/*.whl") + glob.glob("/workspace/nox/pkg/*/wheels/*.whl")
            rc1, o = sh(["python3", "-m", "pip", "install", "--user", "-q", "--no-index", "--find-links", "/workspace/nox/pkg", m], 120) if pk else (1, "no pkg wheels")
            if rc1 != 0: rc1, o = sh(["python3", "-m", "pip", "install", "--user", "-q", m], 180)
            dep = DEPENDENT.get(m); rr = sh(["supervisorctl", "restart", dep], 40)[0] if dep and rc1 == 0 else None
            receipt("R1", "installed" if rc1 == 0 else "install_failed", module=m, rc=rc1, restarted=dep, out=o[-150:], rollback=f"pip uninstall -y {m}")
    # R2 duplicate services -> keep one per registry
    for kw, keep in KEEP_ONE.items():
        run = [p for p, s in S.items() if kw in p and s == "RUNNING"]
        if len(run) > 1 and keep in run:
            for p in run:
                if p != keep: stop_prog("R2", p, f"duplicate {kw}; keep {keep}")
    # R3 forbidden autostart
    forb = FORBID | set((jload(os.path.join(AD, "forbid.json"), []) or []))
    for p in forb:
        if S.get(p) == "RUNNING": stop_prog("R3", p, "unexpected autostart (not in whitelist)")
    # R4 role port down (3 consecutive misses, <=3 restarts/h, then quarantine)
    q = jload(os.path.join(AD, "r4.json"), {}) or {}
    for port, prog in PORTS.items():
        st, _ = http(f"http://127.0.0.1:{port}/health", timeout=6); e = q.setdefault(str(port), {"miss": 0, "times": [], "quarantine": False})
        if st == 200: e["miss"] = 0; continue
        e["miss"] += 1
        if e["miss"] < 3 or e["quarantine"]: continue
        e["times"] = [t for t in e["times"] if now() - t < 3600]
        if len(e["times"]) >= 3: e["quarantine"] = True; receipt("R4", "quarantine", port=port, prog=prog); continue
        if not enabled("R4") or stop_active() or chat_busy(60): receipt("R4", "would_restart", port=port, prog=prog); continue
        e["times"].append(now()); e["miss"] = 0; rc, o = sh(["supervisorctl", "restart", prog], 120); receipt("R4", "restarted", port=port, prog=prog, rc=rc)
    atomic_write(os.path.join(AD, "r4.json"), json.dumps(q))
    # R5 model_truth <-> reality (check only; file is owned by rebuild)
    mt = jload(os.path.join(STATE, "model_truth_20261218.json"), {}); bad = []
    for r in (mt.get("roles") or []):
        if r.get("path") and not os.path.exists(r["path"]): bad.append(("missing_file", r.get("role"), r["path"]))
    atomic_write(os.path.join(AD, "model_truth_check.json"), json.dumps({"ts": iso(), "mismatches": bad}))
    if bad: receipt("R5", "mismatch_flagged", n=len(bad), first=bad[0])
    # R6 low disk / big journal -> rotate (never weights)
    r = reserves()
    jp = os.path.join(HEAL, "journal.jsonl")
    if os.path.exists(jp) and os.path.getsize(jp) > 60 * 2**20:
        if enabled("R6"): os.replace(jp, jp + f".{int(now())}.old"); receipt("R6", "journal_rotated", rollback="rename back")
        else: receipt("R6", "would_rotate_journal")
    if (r["ssd_free_gib"] or 999) < 24: receipt("R6", "disk_low_flag", free=r["ssd_free_gib"], note="owner/rebuild decides candidates; autorules never deletes weights")
    # R7 comm channel + STOP circuit alive (report only)
    c = jload("/workspace/nox/channel/hb.json", {}) if os.path.exists("/workspace/nox/channel/hb.json") else {}
    ok = S.get("nox_drive_channel") == "RUNNING"; receipt("R7", "channel_ok" if ok else "channel_DOWN_flag", supervisor=S.get("nox_drive_channel"), stop_path_checkable=os.path.isdir(os.path.dirname(STOP_FILE))) if (not ok or int(now()) // 600 != jload(os.path.join(AD, "r7.json"), {}).get("b")) else None
    atomic_write(os.path.join(AD, "r7.json"), json.dumps({"b": int(now()) // 600}))
    heartbeat(NAME, state="ok", mode=mode())
if __name__ == "__main__": run_service(NAME, tick, 60)
