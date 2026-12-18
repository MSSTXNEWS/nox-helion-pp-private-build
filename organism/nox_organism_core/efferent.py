"""efferent — эфферентная копия: до хода пишем ожидаемый отклик, после — факт.
prediction_error -> NE up -> reflection flag for Critic -> repeat -> scar_ledger.jsonl (антитело).
Scar requires receipts (turn ids that really exist in efferent.jsonl)."""
import os, json
from .common import *

ERR_REFLECT = 0.35      # error above -> reflection flag
SCAR_WINDOW_S = 6 * 3600

def _err(exp, act):
    """Mean normalized difference over fields present in BOTH. numbers: |a-b|/max(|a|,|b|,1); bool/str: 0/1."""
    ks = [k for k in exp if k in act]
    if not ks: return None
    tot = 0.0
    for k in ks:
        a, b = exp[k], act[k]
        if isinstance(a, bool) or isinstance(b, bool) or isinstance(a, str) or isinstance(b, str): tot += 0.0 if a == b else 1.0
        else:
            try: tot += abs(a - b) / max(abs(a), abs(b), 1.0)
            except Exception: tot += 1.0
    return clamp(tot / len(ks))

class Efferent:
    def __init__(self, p): self.p = p
    @property
    def f(self): return self.p.o("efferent.jsonl")

    def expect(self, turn_id, kind, expected):
        if not turn_id or not isinstance(expected, dict) or not expected: raise ValueError("turn_id and non-empty expected required")
        rec = {"ev": "expect", "turn": str(turn_id), "kind": str(kind), "expected": expected, "ts": now()}
        jappend(self.f, rec); return rec

    def observe(self, turn_id, actual, nc=None):
        """returns dict(error, reflect, scar). Needs a prior expect, else no record (no receipt -> no write)."""
        recs = jtail(self.f, 400)
        exp = next((r for r in reversed(recs) if r.get("ev") == "expect" and r.get("turn") == str(turn_id)), None)
        if exp is None: return {"error": None, "reflect": False, "scar": None, "why": "no_expect_receipt"}
        e = _err(exp["expected"], actual)
        if e is None: return {"error": None, "reflect": False, "scar": None, "why": "no_common_fields"}
        obs = {"ev": "observe", "turn": str(turn_id), "kind": exp["kind"], "actual": actual, "error": round(e, 4), "ts": now()}
        jappend(self.f, obs)
        out = {"error": e, "reflect": False, "scar": None}
        if e >= ERR_REFLECT:
            out["reflect"] = True
            if nc is not None: nc.kick_ne(min(1.0, e))
            atomic_write(self.p.o("reflect_flag.json"), json.dumps({"turn": str(turn_id), "kind": exp["kind"], "error": round(e, 4), "ts": now(), "for": "critic"}))
            prev = [r for r in recs if r.get("ev") == "observe" and r.get("kind") == exp["kind"] and r.get("error", 0) >= ERR_REFLECT
                    and now() - r.get("ts", 0) <= SCAR_WINDOW_S and r.get("turn") != str(turn_id)]
            if prev: out["scar"] = self._scar(exp["kind"], [prev[-1]["turn"], str(turn_id)], e)
        return out

    def _scar(self, kind, turns, e):
        have = {r.get("turn") for r in jtail(self.f, 800) if r.get("ev") == "observe"}
        if not all(t in have for t in turns): return None      # no receipt, no scar
        rec = {"ts": now(), "kind": kind, "receipts": turns, "error": round(e, 4),
               "lesson": f"repeat prediction miss in '{kind}': expectation model needs revision",
               "rule": "антитело: перед ходом этого типа запрашивать рефлексию Критика"}
        rec["id"] = sha256(canon(rec))[:12]; rec["status"] = "quarantine"
        jappend(self.p.o("scar_quarantine.jsonl"), rec); return rec

    def promote(self, scar_id, check_receipt):
        """Quarantined scar -> scar_ledger.jsonl only with a check receipt (owner/critic verification on real logs)."""
        if not check_receipt: raise ValueError("check receipt required")
        q = next((r for r in jtail(self.p.o("scar_quarantine.jsonl"), 500) if r.get("id") == scar_id), None)
        if q is None: return None
        done = {**q, "status": "promoted", "check": str(check_receipt), "ts_promoted": now()}
        jappend(self.p.o("scar_ledger.jsonl"), done); return done

def pymdp_adapter():
    """Optional inferactively-pymdp bridge (small model, CPU only, per contract). Without the package -> honest 'not_available', no imitation."""
    try:
        import pymdp  # noqa
        return {"status": "available", "wired": False, "note": "package present; generative model must be defined by owner/Thought; not simulated here"}
    except Exception:
        return {"status": "not_available"}
