# -*- coding: utf-8 -*-
"""NX10-P03(-01/-02/-03): заморозка вероятностей до исхода, Brier (тело/совет/база), парный бутстреп 95% ИД. stdlib."""
import hashlib, json, random

class Book:
    def __init__(self, clock): self.clock = clock; self.q = {}; self.f = []   # f: append-only
    def question(self, qid, rule, deadline, sources, base_rate, topic="общее"):
        self.q[qid] = dict(rule=rule, deadline=deadline, sources=sources, base=base_rate, topic=topic, outcome=None, void=False)
    def freeze(self, qid, kind, p, sources_ver, method):
        """kind: base|body|council. Поздняя версия не заменяет старую: добавляется отдельной записью, late=True."""
        q = self.q[qid]; now = self.clock(); assert 0 <= p <= 1
        late = now > q["deadline"] or q["outcome"] is not None
        rec = dict(qid=qid, kind=kind, p=p, ver=sources_ver, t=now, method=method, late=late, seq=len(self.f))
        rec["h"] = hashlib.sha256(json.dumps(rec, sort_keys=True).encode()).hexdigest()[:12]; self.f.append(rec); return rec
    def resolve(self, qid, outcome=None, void=False):
        q = self.q[qid]; q["outcome"] = outcome; q["void"] = bool(void)
    def rows(self):
        """Строки: ok / void / late отдельно; baseline = историческая частота, если нет записи базы."""
        out = {"ok": [], "void": [], "late": [], "missing": []}
        for qid, q in self.q.items():
            if q["void"]: out["void"].append(qid); continue
            if q["outcome"] is None: continue
            first = {}
            for r in self.f:
                if r["qid"] == qid and not r["late"] and r["kind"] not in first: first[r["kind"]] = r["p"]
            first.setdefault("base", q["base"])
            if "body" in first and "council" in first: out["ok"].append((qid, q["outcome"], first["base"], first["body"], first["council"], q["topic"]))
            else: out["missing"].append((qid, "нет замороженной записи" ))
            if any(r["qid"] == qid and r["late"] for r in self.f): out["late"].append(qid)
        return out

def brier(ps, ys): return sum((p - y) ** 2 for p, y in zip(ps, ys)) / len(ys)

def paired_ci(pa, pb, ys, B=2000, seed=7, level=0.95):
    """Парная разница Brier (a − b) с бутстреп-ИД; воспроизводимо по p и y."""
    n = len(ys); d = [(a - y) ** 2 - (b - y) ** 2 for a, b, y in zip(pa, pb, ys)]
    rnd = random.Random(seed); ms = sorted(sum(d[rnd.randrange(n)] for _ in range(n)) / n for _ in range(B))
    lo, hi = ms[int((1 - level) / 2 * B)], ms[int((1 + level) / 2 * B) - 1]
    return sum(d) / n, lo, hi

def report(book):
    r = book.rows(); ok = r["ok"]
    if not ok: return {"verdict": "нет разрешённых вопросов", "rows": {k: len(v) for k, v in r.items()}}
    ys = [x[1] for x in ok]; base = [x[2] for x in ok]; body = [x[3] for x in ok]; cou = [x[4] for x in ok]
    m, lo, hi = paired_ci(cou, body, ys)
    verdict = "совет лучше тела" if hi < 0 else ("тело лучше совета" if lo > 0 else "неопределённо: интервал пересекает ноль — преимущество не заявляется")
    topics = {}
    for t in {x[5] for x in ok}:
        s = [x for x in ok if x[5] == t]; topics[t] = {"n": len(s), "gain": brier([x[3] for x in s], [x[1] for x in s]) - brier([x[4] for x in s], [x[1] for x in s])}
    return {"brier": {"base": brier(base, ys), "body": brier(body, ys), "council": brier(cou, ys)}, "diff_council_minus_body": {"mean": m, "lo": lo, "hi": hi},
            "verdict": verdict, "topics": topics, "void": r["void"], "late": r["late"], "missing": r["missing"], "n": len(ok)}
