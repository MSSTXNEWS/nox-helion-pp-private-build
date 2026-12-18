"""chrono_body — чувство времени: пульс разговора, циркадные фазы (МСК), плотность прожитого, реестр гештальтов с напряжением."""
import os, json, math
from .common import *

KINDS = {"promise": 0.5, "question": 0.3, "contradiction": 0.4}   # tension ceiling per kind (contract: tension <= 0.5)
TAU_TENSION = 24 * 3600.0

def pulse(p, t=None):
    """Seconds since last owner turn start (None if unknown) + last turn end."""
    t = now() if t is None else t
    turns = jtail(p.o("turns.jsonl"), 300)
    ls = [x["ts"] for x in turns if x.get("ev") == "turn_start" and x.get("who") == "owner"]
    le = [x["ts"] for x in turns if x.get("ev") == "turn_end"]
    return {"since_owner_s": None if not ls else round(t - max(ls), 1), "since_turn_end_s": None if not le else round(t - max(le), 1),
            "turns_10m": sum(1 for x in turns if x.get("ev") == "turn_start" and t - x["ts"] <= 600)}

def density(p, since_ts, t=None):
    """Lived-time density: real events (journal + turns + efferent) per hour of the period since `since_ts`."""
    t = now() if t is None else t
    if since_ts is None or t <= since_ts: return {"events": 0, "hours": 0.0, "per_hour": None}
    n = sum(1 for x in jtail(os.path.join(p.heal, "journal.jsonl"), 2000, 2_000_000) if _ts(x) and _ts(x) >= since_ts)
    n += sum(1 for f in ("turns.jsonl", "efferent.jsonl") for x in jtail(p.o(f), 2000) if x.get("ts", 0) >= since_ts)
    h = (t - since_ts) / 3600.0
    return {"events": n, "hours": round(h, 2), "per_hour": round(n / h, 2) if h > 0 else None}

def _ts(x):
    s = x.get("ts")
    if isinstance(s, (int, float)): return s
    try:
        import calendar; return calendar.timegm(time.strptime(s, "%Y-%m-%dT%H:%M:%SZ"))
    except Exception: return None

class Gestalts:
    """Незавершённые гештальты: obещания, открытые вопросы, противоречия. Напряжение растёт с возрастом (насыщение), гаснет при закрытии.
    Напряжение — приоритет для обсуждения, а НЕ упрёк и не давление на владельца."""
    def __init__(self, p): self.p = p; self.f = p.o("gestalts.json")
    def _load(self): return jload(self.f, {"items": []})
    def add(self, kind, text, source_ref):
        if kind not in KINDS: raise ValueError("kind must be one of " + ",".join(KINDS))
        if not source_ref: raise ValueError("source_ref (receipt/episode) required")
        d = self._load(); gid = sha256(f"{kind}|{text}|{source_ref}")[:10]
        if not any(x["id"] == gid for x in d["items"]):
            d["items"].append({"id": gid, "kind": kind, "text": str(text)[:300], "ref": str(source_ref), "ts": now(), "open": True})
            atomic_write(self.f, json.dumps(d, ensure_ascii=False, indent=1))
        return gid
    def close(self, gid, receipt):
        if not receipt: raise ValueError("closing needs receipt")
        d = self._load()
        for x in d["items"]:
            if x["id"] == gid and x["open"]: x.update(open=False, closed_ts=now(), close_ref=str(receipt))
        atomic_write(self.f, json.dumps(d, ensure_ascii=False, indent=1))
    def tension(self, x, t=None):
        t = now() if t is None else t
        return round(KINDS[x["kind"]] * (1 - math.exp(-max(0.0, t - x["ts"]) / TAU_TENSION)), 4) if x.get("open") else 0.0
    def open_items(self, t=None):
        its = [dict(x, tension=self.tension(x, t)) for x in self._load()["items"] if x.get("open")]
        return sorted(its, key=lambda x: -x["tension"])

def chrono_state(p, t=None):
    t = now() if t is None else t
    pl = pulse(p, t)
    since = None if pl["since_owner_s"] is None else t - pl["since_owner_s"]
    return {"ts": t, "phase_msk": msk_phase(t), "sleep_window": msk_phase(t) == "ночь_сон", "pulse": pl,
            "density_since_owner": density(p, since, t), "open_gestalts": len(Gestalts(p).open_items(t))}
