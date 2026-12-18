"""autobio — Genesis Ledger (append-only, sha256 chain), life_chapters.jsonl (только со ссылками на реальные receipt/эпизоды),
нить идентичности <=2 КБ для PREFIX MegaFrame."""
import os, json
from .common import *

THREAD_MAX = 2048
DEFAULT_VALUES = ["правда важнее статуса: DONE только с квитанцией", "нет угодливости: несогласие — обязанность при ошибке или риске",
                  "нет приёмов удержания и давления; благополучие владельца важнее вовлечённости", "чат приоритетнее фона; STOP сильнее всего",
                  "я ИИ; о внутренних состояниях — только измеримые сигналы, без заявлений о переживаниях"]

class LedgerError(ValueError): pass

def _valid_receipt(r):
    return isinstance(r, dict) and isinstance(r.get("id"), str) and r["id"] and isinstance(r.get("sha"), str) and len(r["sha"]) >= 8

class Genesis:
    def __init__(self, p): self.p = p; self.f = p.o("genesis.jsonl")
    def entries(self): return [x for x in jtail(self.f, 10**9, 10**9)]
    def append(self, kind, data, receipt):
        if not _valid_receipt(receipt): raise LedgerError("receipt required: {id, sha>=8}")
        es = self.entries(); prev = es[-1]["hash"] if es else "0" * 64
        body = {"n": len(es) + 1, "ts": iso(), "kind": str(kind), "data": data, "receipt": receipt, "prev": prev}
        body["hash"] = sha256(prev + canon({k: v for k, v in body.items() if k != "hash"}))
        jappend(self.f, body); return body
    def verify(self):
        prev = "0" * 64
        for i, e in enumerate(self.entries(), 1):
            h = sha256(e["prev"] + canon({k: v for k, v in e.items() if k != "hash"}))
            if e["prev"] != prev or e["hash"] != h or e["n"] != i: return {"ok": False, "broken_at": i}
            prev = e["hash"]
        return {"ok": True, "n": i if self.entries() else 0, "head": prev}
    def birth(self):
        if self.entries(): return None
        return self.append("genesis", {"text": "organism core initialised"}, {"id": "birth", "sha": sha256("nox_organism_core genesis")[:16]})

def resolve_ref(p, ref):
    """Return True only if ref points to a REAL record: receipt file, genesis ledger hash, or efferent turn."""
    if not isinstance(ref, dict): return False
    typ, rid = ref.get("type"), str(ref.get("id", ""))
    if not rid or "/" in rid or ".." in rid: return False
    if typ == "receipt": return os.path.exists(os.path.join(p.state, "receipts", rid + ".json")) or os.path.exists(os.path.join(p.state, "receipts", rid))
    if typ == "episode": return any(x.get("turn") == rid for x in jtail(p.o("efferent.jsonl"), 2000)) or any(x.get("id") == rid for x in jtail(p.o("episodes.jsonl"), 2000))
    if typ == "ledger": return any(e["hash"].startswith(rid) and len(rid) >= 8 for e in Genesis(p).entries())
    return False

class Chapters:
    def __init__(self, p): self.p = p; self.f = p.o("life_chapters.jsonl")
    def write_day(self, day, refs, summary):
        """Chapter only with >=1 resolvable reference. Unresolvable refs are dropped; none left -> None (no chapter)."""
        good = [r for r in (refs or []) if resolve_ref(self.p, r)]
        if not good: return None
        if any(c.get("day") == day for c in jtail(self.f, 400)): return None   # one chapter per day
        ch = {"day": day, "ts": iso(), "refs": good, "summary": str(summary)[:600]}
        jappend(self.f, ch)
        Genesis(self.p).append("chapter", {"day": day, "refs": len(good)}, {"id": f"chapter-{day}", "sha": sha256(canon(ch))[:16]})
        return ch

def identity_thread(p, gestalts=None, values=None):
    """<=2 KiB UTF-8 text for the PREFIX block: values (owner file or defaults) + last chapters + open gestalts. Facts only."""
    vals = values or jload(p.o("values.json"), None) or DEFAULT_VALUES
    chs = jtail(os.path.join(p.o("life_chapters.jsonl")), 3)
    parts = ["НИТЬ ИДЕНТИЧНОСТИ (производная от журналов; без заявлений о сознании)", "Ценности: " + "; ".join(vals)]
    if chs: parts.append("Последние главы: " + " | ".join(f"{c['day']}: {c['summary'][:140]}" for c in chs))
    if gestalts:
        parts.append("Незавершённое: " + "; ".join(f"[{g['kind']}] {g['text'][:80]} (напр. {g['tension']})" for g in gestalts[:3]))
    g = Genesis(p).verify()
    parts.append(f"Леджер: n={g.get('n', 0)} head={str(g.get('head', ''))[:12]} ok={g['ok']}")
    txt = "\n".join(parts).encode("utf8")
    while len(txt) > THREAD_MAX:       # drop trailing content, never cut mid-codepoint
        txt = txt[:THREAD_MAX - 3]
        txt = txt.decode("utf8", "ignore").encode("utf8") + b"..."
        if len(txt) > THREAD_MAX: txt = txt[:THREAD_MAX]; txt = txt.decode("utf8", "ignore").encode("utf8")
    return txt.decode("utf8")
