"""Адаптеры шины nox_codec — ТОЛЬКО существующие опкоды (контракт ORGANISM_INTERFACE_20261218): EVENT soul.axes|soul.pe|soul.gestalt,
THOUGHT predict, MEM_PUT (глава tier 2, Genesis tier 7), PREFIX (нить, не чаще 1/сутки), ERR. src = service:nox_life.
Новых опкодов нет (AFFECT/SELF/... — ступень S3). Записи: schema v1, seq, digest. nox_codec из accel/ если импортируется, иначе локальная запись той же формы.
Запись в state: bus_out.jsonl; реальная отправка в сокет — только MODE=apply и если есть bus.send."""
import os, sys, itertools
from .common import *

SCHEMA_VERSION = 1
SRC = "service:nox_life"
OPS = {"PING": 1, "REQ": 2, "RESP": 3, "THOUGHT": 4, "MEM_PUT": 5, "MEM_GET": 6, "ROUTE": 7, "SWAP": 8, "PREFIX": 9, "EVENT": 10, "ERR": 11}
_seq = itertools.count(1)

def _codec(p):
    path = os.path.join(p.root, "accel"); sys.path.insert(0, path)
    try:
        from nox_codec import codec; return codec
    except Exception: return None
    finally:
        try: sys.path.remove(path)
        except ValueError: pass

def make(p, op, body):
    c = _codec(p)
    if c is not None:
        try: return c.make(op, body, src=SRC)
        except Exception as e: return make_err(p, "organism.codec", repr(e)[:120], _nested=True)
    seq = next(_seq); ts = int(now() * 1000)
    rec = {"v": SCHEMA_VERSION, "op": OPS[op], "seq": seq, "ts": ts, "src": SRC, "dst": "*", "body": body}
    rec["dg"] = sha256(canon(rec))[:16]; rec["codec"] = "fallback"
    return rec

def make_err(p, code, msg, _nested=False):
    seq = next(_seq); ts = int(now() * 1000)
    rec = {"v": SCHEMA_VERSION, "op": OPS["ERR"], "seq": seq, "ts": ts, "src": SRC, "dst": "*", "body": {"code": code, "msg": msg}}
    rec["dg"] = sha256(canon(rec))[:16]; rec["codec"] = "fallback"; return rec

def log(p, rec):
    j = dict(rec)
    if isinstance(j.get("dg"), bytes): j["dg"] = j["dg"].hex()
    jappend(p.o("bus_out.jsonl"), j); return rec

def ev_axes(p, axes, reason_refs=()):
    for k, x in axes.items():
        if not (0.0 <= x <= 1.0) or x != x: return log(p, make_err(p, "organism.axes", f"{k} out of range"))
    return log(p, make(p, "EVENT", {"name": "soul.axes", "data": {**axes, "t": int(now()), "reason_refs": list(reason_refs), "v": 1}}))

def ev_pe(p, action_id, expected, observed, err, domain):
    return log(p, make(p, "EVENT", {"name": "soul.pe", "data": {"action_id": str(action_id), "expected_sha": sha256(canon(expected))[:16],
                                                               "observed_sha": sha256(canon(observed))[:16], "err": float(err), "domain": str(domain)}}))

def thought_predict(p, action_id, text, conf):
    return log(p, make(p, "THOUGHT", {"kind": "predict", "text": str(text), "conf": float(conf), "refs": [str(action_id)]}))

def ev_gestalt(p, g):
    return log(p, make(p, "EVENT", {"name": "soul.gestalt", "data": {"id": g["id"], "kind": g["kind"], "tension": min(0.5, float(g.get("tension", 0.0))), "opened": int(g["ts"])}}))

def mem_chapter(p, ch):
    return log(p, make(p, "MEM_PUT", {"tier": 2, "key": f"chapter/{ch['day']}", "text": ch["summary"],
                                       "meta": {"kind": "chapter", "refs": [r["id"] for r in ch["refs"]], "provenance": "sleep", "sha": sha256(canon(ch))}}))

def mem_genesis(p, e):
    return log(p, make(p, "MEM_PUT", {"tier": 7, "key": f"genesis/{e['n']}", "text": canon(e["data"]), "meta": {"kind": "genesis", "prev_sha": e["prev"], "sha": e["hash"]}}))

def prefix_thread(p, thread_text):
    """At most once per 24 h (state mark file)."""
    last = jload(p.o("prefix_mark.json"), {}).get("ts", 0)
    if now() - last < 86400: return None
    atomic_write(p.o("prefix_mark.json"), '{"ts": %d}' % now())
    return log(p, make(p, "PREFIX", {"hash": sha256(thread_text), "model": "body", "action": "save"}))
