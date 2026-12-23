"""Заготовки (балванки) для писателя: рой дописывает каркас под свою задачу. Только безопасные модули."""
S = {
 "validator": (r"провер|валид|схем|контракт|формат|обязател|valid|check", '''def validate(data):
    errors = []
    if not isinstance(data, dict):
        return {"ok": False, "errors": ["не словарь"]}
    for field, kind in (("id", str),):
        if not isinstance(data.get(field), kind):
            errors.append(field)
    return {"ok": not errors, "errors": errors}'''),
 "state": (r"статус|состояни|переход|фаз|lifecycle|state", '''ALLOWED = {"new": {"run"}, "run": {"done", "fail"}, "fail": {"run"}, "done": set()}
def step(state, target):
    if target not in ALLOWED.get(state, set()):
        return {"ok": False, "state": state}
    return {"ok": True, "state": target}'''),
 "limit": (r"лимит|резерв|порог|квот|бюджет|vram|ram|ssd|limit|guard", '''def admit(used, total, need, reserve):
    free = total - used
    ok = need >= 0 and free - need >= reserve
    return {"ok": ok, "free": free, "reason": "" if ok else "резерв"}'''),
 "retry": (r"повтор|лечен|лечи|восстанов|сбо|отказ|retry|heal", '''def next_try(attempt, max_tries=3, base=2.0, cap=60.0):
    if attempt >= max_tries:
        return None
    return min(cap, base * (2 ** attempt))'''),
 "metric": (r"метрик|замер|скорост|задержк|статист|метр|latency|metric", '''def summary(values):
    v = sorted(x for x in values if isinstance(x, (int, float)))
    if not v:
        return {"n": 0, "avg": None, "p95": None}
    return {"n": len(v), "avg": sum(v) / len(v), "p95": v[min(len(v) - 1, int(0.95 * len(v)))]}'''),
 "queue": (r"очеред|приоритет|распредел|планир|шин|событ|queue|bus|schedul", '''def take(tasks, done, limit):
    ready = [t for t in tasks if t["id"] not in done and all(d in done for d in t.get("deps", []))]
    return sorted(ready, key=lambda t: (t.get("prio", 9), t["id"]))[:max(0, limit)]'''),
 "dedup": (r"дубл|уник|слия|реестр|каталог|индекс|dedup|registry", '''def merge(rows):
    out = {}
    for r in rows:
        if r.get("id"):
            out.setdefault(r["id"], {}).update({k: v for k, v in r.items() if v is not None})
    return [out[k] for k in sorted(out)]'''),
}
def pick(text):
    import re
    for name, (rx, code) in S.items():
        if re.search(rx, text, re.I):
            return name, code
    return None, ""
