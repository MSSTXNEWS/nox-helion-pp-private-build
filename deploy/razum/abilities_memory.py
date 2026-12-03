# -*- coding: utf-8 -*-
"""Способности разума M (память, время, источники): M043,M044,M045,M046,M047,M052,M057,M058,M061,M062,M064,M065,M066,M083,M084.
In-memory механика (stdlib); персистентность и живая выдача — через существующие memory.py/projmem.py (подключение — HOLD)."""
import hashlib, json, re

# ---- M043 эпизодическая память
class Episodes:
    def __init__(self): self._e, self._n = {}, 0
    def add(self, date, event, result, project):
        self._n += 1; ref = f"EP{self._n:04d}"
        self._e[ref] = {"ref": ref, "date": date, "event": event, "result": result, "project": project}; return ref
    def get(self, ref): return self._e.get(ref)   # ровно этот эпизод, не «похожий»

# ---- M044 якоря и индекс источников
class SourceIndex:
    def __init__(self): self.src, self.anchor = {}, {}
    def add_source(self, sid, version, text): self.src[sid] = {"version": version, "text": text, "available": True}
    def anchor_decision(self, decision, sid, span): self.anchor[decision] = (sid, span)
    def mark_unavailable(self, sid): self.src[sid]["available"] = False
    def open(self, decision):
        sid, (a, b) = self.anchor[decision]; s = self.src[sid]
        if not s["available"]: return {"status": "SOURCE_UNAVAILABLE", "source": sid, "version": s["version"], "mark": "источник недоступен"}
        return {"status": "ok", "source": sid, "version": s["version"], "fragment": s["text"][a:b]}

# ---- M045/M046 версии фактов во времени (битемпорально)
class BiTemporal:
    """Версия: valid [from,to) — когда истинно в мире; recorded — когда стало известно системе. Даты ISO (строки сравнимы)."""
    def __init__(self): self.v = []
    def put(self, key, value, valid_from, valid_to=None, recorded="0000"):
        self.v.append({"key": key, "value": value, "from": valid_from, "to": valid_to, "rec": recorded})
    def as_of(self, key, valid_at, known_at="9999"):
        c = [x for x in self.v if x["key"] == key and x["rec"] <= known_at and x["from"] <= valid_at and (x["to"] is None or valid_at < x["to"])]
        if not c: return None
        return max(c, key=lambda x: x["rec"])   # поздняя запись о том же моменте перекрывает раннюю
    def versions(self, key): return sorted((x for x in self.v if x["key"] == key), key=lambda x: (x["from"], x["rec"]))

# ---- M047 граф противоречий
class ConflictGraph:
    def __init__(self): self.vals, self.closed = {}, {}
    def record(self, qty, value, source): self.vals.setdefault(qty, []).append({"value": value, "source": source})
    def conflicts(self):
        return {q: v for q, v in self.vals.items() if len({json.dumps(x["value"]) for x in v}) > 1 and q not in self.closed}
    def resolve(self, qty, decisive_value, measurement, explanation):
        """Закрывает только если решающее значение есть среди записанных; обе исходные записи сохраняются."""
        if decisive_value not in [x["value"] for x in self.vals.get(qty, [])]: return {"closed": False, "why": "решающее значение не среди источников"}
        self.closed[qty] = {"value": decisive_value, "by": measurement, "why": explanation}; return {"closed": True, **self.closed[qty], "kept": self.vals[qty]}

# ---- M052 защита критичной памяти от сжатия
def compress(history, keep_budget):
    """history [{'text','protected'}]; protected остаётся дословно, прочее сжимается до keep_budget записей-сводок."""
    prot = [h for h in history if h.get("protected")]
    rest = [h["text"] for h in history if not h.get("protected")]
    summ = [{"text": "[сводка %d записей] " % len(rest) + "; ".join(t[:20] for t in rest[:keep_budget]), "protected": False}] if rest else []
    return prot + summ

# ---- M057 канонические имена/даты/единицы
_MON = {"янв": 1, "фев": 2, "мар": 3, "апр": 4, "мая": 5, "май": 5, "июн": 6, "июл": 7, "авг": 8, "сен": 9, "окт": 10, "ноя": 11, "дек": 12}
def canon_date(s):
    s = s.strip(); m = re.fullmatch(r"(\d{1,2})\.(\d{1,2})\.(\d{4})", s)
    if m: return f"{m[3]}-{int(m[2]):02d}-{int(m[1]):02d}"
    m = re.fullmatch(r"(\d{1,2})\s+([а-я]+)\s+(\d{4})", s.lower())
    if m and m[2][:3] in _MON: return f"{m[3]}-{_MON[m[2][:3]]:02d}-{int(m[1]):02d}"
    return s if re.fullmatch(r"\d{4}-\d\d-\d\d", s) else None
def canon_path(p): return re.sub(r"/+", "/", p.replace("\\", "/")).rstrip("/") or "/"
class Names:
    def __init__(self): self.alias, self.disp = {}, {}
    def add(self, canon, *aliases):
        for a in (canon,) + aliases: self.alias[self._k(a)] = canon
        self.disp[canon] = canon
    @staticmethod
    def _k(s): return re.sub(r"[\s.\-]+", " ", s.lower().replace("ё", "е")).strip()
    def find(self, written):
        c = self.alias.get(self._k(written))
        return {"entity": c, "as_written": written} if c else None   # исходное написание сохраняется

# ---- M058 кэш выводов с инвалидацией
class InferCache:
    def __init__(self): self.inputs, self.items = {}, {}
    def set_input(self, name, ver):
        self.inputs[name] = ver
    def put(self, key, value, depends):
        self.items[key] = {"value": value, "deps": {d: self.inputs[d] for d in depends}}
    def get(self, key):
        it = self.items.get(key)
        if not it: return None
        return it["value"] if all(self.inputs.get(d) == v for d, v in it["deps"].items()) else None

# ---- M061 память неудач инструментов
class ToolFailMemory:
    def __init__(self, allowed): self.allowed, self.log = allowed, []   # allowed: {format: [читатели по порядку]}
    def read(self, fmt, readers):
        """readers {имя: fn(); бросает при ошибке}. Пробуем основной; после повторной ошибки — заранее разрешённый совместимый."""
        order = self.allowed.get(fmt, [])
        fails = sum(1 for l in self.log if l["fmt"] == fmt and l["ok"] is False and l["reader"] == order[0]) if order else 0
        seq = order if fails < 1 else order[1:] + order[:1][:0]
        for r in seq:
            if r not in order: continue    # неразрешённый читатель не используется
            try:
                v = readers[r](); self.log.append({"fmt": fmt, "reader": r, "ok": True}); return {"reader": r, "value": v}
            except Exception as e:
                self.log.append({"fmt": fmt, "reader": r, "ok": False, "err": type(e).__name__})
        return {"reader": None, "value": None}

# ---- M062 карантин внешнего контента
class PrefStore:
    def __init__(self): self.prefs, self.quarantine = {}, []
    def set_owner(self, k, v): self.prefs[k] = v
    def ingest(self, k, v, source, owner_confirmed=False):
        if source == "owner" or owner_confirmed: self.prefs[k] = v; return "applied"
        self.quarantine.append({"k": k, "v": v, "source": source}); return "quarantined"
    def release(self, idx, by_owner):
        if not by_owner: return False
        q = self.quarantine.pop(idx); self.prefs[q["k"]] = q["v"]; return True

# ---- M064 целостность
def _h(x): return hashlib.sha256(json.dumps(x, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
class IntegrityStore:
    def __init__(self): self.rec, self.sum = {}, {}
    def put(self, k, v): self.rec[k] = v; self.sum[k] = _h(v)
    def audit(self): return sorted(k for k, v in self.rec.items() if _h(v) != self.sum[k])
    def query(self, k):
        """Нарушенная запись до выдачи отмечается и в обычную выдачу не попадает."""
        if k in self.audit(): return {"status": "CORRUPT", "value": None}
        return {"status": "ok", "value": self.rec.get(k)}

# ---- M065 изоляция по человеку и проекту
class IsolatedMem:
    def __init__(self): self.d, self.cache = {}, {}
    def put(self, person, project, key, v): self.d.setdefault((person, project), {})[key] = v
    def query(self, person, project, key):
        ck = (person, project, key)     # ключ кэша включает область
        if ck not in self.cache: self.cache[ck] = self.d.get((person, project), {}).get(key)
        return self.cache[ck]

# ---- M066 метапамять
class MetaMem:
    def __init__(self): self.m = {}
    def register(self, topic, kind, location, checked): self.m[topic] = {"kind": kind, "location": location, "last_checked": checked}
    def where(self, topic): return self.m.get(topic) or {"status": "unknown"}

# ---- M083 проспективная память
class Prospective:
    def __init__(self): self.rules, self.fired = [], set()
    def add(self, trigger, reminder): self.rules.append({"trigger": trigger, "reminder": reminder, "done": False})
    def event(self, event_id, name):
        if event_id in self.fired: return []        # повторная доставка того же события
        self.fired.add(event_id); out = []
        for r in self.rules:
            if r["trigger"] == name and not r["done"]: r["done"] = True; out.append(r["reminder"])
        return out

# ---- M084 открытые петли
class OpenLoops:
    def __init__(self): self.loops = {}
    def promise(self, lid, text): self.loops[lid] = {"text": text, "open": True}
    def close(self, lid, artifact_exists, verified, confirmation=None):
        if artifact_exists and verified and confirmation: self.loops[lid]["open"] = False; return True
        return False
    def open_list(self): return sorted(k for k, v in self.loops.items() if v["open"])
