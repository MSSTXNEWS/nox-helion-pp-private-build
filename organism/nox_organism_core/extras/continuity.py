"""continuity — измеримая непрерывность между снимками. self_hash = sha256(core_hash:boot_id) (SOUL/core + загрузка ОС).
Память soul/core.yaml и goals.json ТОЛЬКО читаются. Первый снимок: continuity=None (нет с чем сравнивать), без фиктивного 1.0.
continuity = пройдено/применимо из проверок: core_hash не изменился; цепочка Genesis цела; число записей Genesis не уменьшилось."""
import os, json
from ..common import *
from ..autobio import Genesis

def boot_id():
    try: return open("/proc/sys/kernel/random/boot_id").read().strip()
    except Exception: return None

def core_hash(p):
    parts = []
    for name in ("core.yaml", "SOUL.md"):
        for base in (p.org, os.path.join(p.root, "soul_memfs")):
            f = os.path.join(base, name)
            try: parts.append(name + ":" + sha256(open(f, "rb").read()))
            except Exception: pass
    return sha256("|".join(sorted(parts)))[:16] if parts else None

def goals_hash(p):
    try: return sha256(open(os.path.join(p.state, "goals.json"), "rb").read())[:16]
    except Exception: return None

def snapshot(p):
    d = os.path.join(p.state, "mind"); f = os.path.join(d, "continuity.jsonl")
    ch = core_hash(p); bid = boot_id(); g = Genesis(p); v = g.verify(); n = len(g.entries())
    prev = (jtail(f, 1) or [None])[-1]
    snap = {"ts": iso(), "boot_id": bid, "core_hash": ch, "goals_hash": goals_hash(p),
            "self_hash": sha256(f"{ch}:{bid}")[:16] if ch else None, "genesis_n": n, "genesis_ok": bool(v.get("ok"))}
    checks = {}
    if prev is not None:
        if ch and prev.get("core_hash"): checks["core_unchanged"] = ch == prev["core_hash"]
        checks["genesis_chain_ok"] = snap["genesis_ok"]
        if isinstance(prev.get("genesis_n"), int): checks["genesis_not_shrunk"] = n >= prev["genesis_n"]
        snap["rebooted"] = bool(bid and prev.get("boot_id") and bid != prev["boot_id"])
    out = dict(snap); out["checks"] = checks
    out["continuity"] = round(sum(checks.values()) / len(checks), 3) if checks else None
    out["t7_pass"] = (out["continuity"] == 1.0) if checks else None
    out["note"] = "first_snapshot_nothing_to_compare" if prev is None else ("core_missing" if not ch else "ok")
    jappend(f, snap); atomic_write(os.path.join(d, "continuity.json"), json.dumps(out, ensure_ascii=False, indent=1))
    return out
