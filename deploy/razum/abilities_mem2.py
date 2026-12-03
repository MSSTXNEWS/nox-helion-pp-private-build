# -*- coding: utf-8 -*-
"""Способности M, заход 2 (память/источники/проверка): M049 M050 M055 M056 M063 M069 M147 M150 M154 M182 M197 M200.
Смысловая близость — через подключаемый эмбеддер; без весов используется лексико-концептный (синонимы+n-граммы), живой эмбеддер — HOLD(K1)."""
import re, math, json
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo

def _tok(s): return re.findall(r"[\w\-]+", s.lower())
def _stem(w): return w[:5] if len(w) > 5 else w
_SYN = [{"авария", "сбой", "инцидент", "поломка", "падение"}, {"решение", "выбор", "вердикт"}, {"повторить", "воспроизвести", "процедура", "инструкция", "шаги"}, {"причина", "почему", "потому", "основание"}]
def _concepts(s):
    t = {_stem(w) for w in _tok(s)}; out = set(t)
    for g in _SYN:
        if t & {_stem(x) for x in g}: out |= {"§" + str(sorted(g)[0])}
    return out
def sem_sim(a, b):
    A, B = _concepts(a), _concepts(b); return len(A & B) / (len(A | B) or 1)

# ---- M050 гибридный поиск: точный код по буквальному совпадению + смысловая близость; слияние RRF
_CODE = re.compile(r"^[A-ZА-Я0-9]{2,}[-_][A-Za-zА-Яа-я0-9\-_]+$|^[A-Z]{2,}\d{2,}$")
def hybrid_search(q, docs, embed=None, k=5):
    """docs {id: text}. embed(a,b)->sim (по умолчанию sem_sim). Редкий код -> exact; описание другими словами -> semantic."""
    sim = embed or sem_sim; codes = [t for t in re.findall(r"\S+", q) if _CODE.match(t.strip(".,;:()"))]
    exact = [i for i, d in sorted(docs.items()) if any(c.strip(".,;:()") in d for c in codes)]
    sem = sorted(((sim(q, d), i) for i, d in docs.items()), key=lambda x: (-x[0], x[1])); sem = [i for s, i in sem if s > 0]
    score = {}
    for r, i in enumerate(exact): score[i] = score.get(i, 0) + 2.0 / (1 + r)
    for r, i in enumerate(sem): score[i] = score.get(i, 0) + 1.0 / (1 + r + 1)
    return {"hits": sorted(score, key=lambda i: (-score[i], i))[:k], "exact": exact, "semantic": sem[:k]}

# ---- M049 переранжирование по намерению (почему / как повторить)
_INTENT = [("why", r"почему|зачем|причин|why|por qué"), ("how", r"как (повтор|сделать|воспроизв)|how to|повторить|воспроизв")]
def intent_of(q):
    for n, p in _INTENT:
        if re.search(p, q.lower()): return n
    return "any"
def rerank_by_intent(q, items):
    """items [{'id','kind':'decision'|'procedure'|...,'score'}]: why -> протокол решения, how -> процедура. Содержимое не меняется."""
    it = intent_of(q); boost = {"why": "decision", "how": "procedure"}.get(it)
    out = [{**x, "final": x["score"] + (1.0 if boost and x["kind"] == boost else 0)} for x in items]
    return {"intent": it, "ranked": [x["id"] for x in sorted(out, key=lambda x: (-x["final"], x["id"]))]}

# ---- M055 граф сущностей: одно имя, разные id — отдельные связи
class EntityGraph:
    def __init__(self): self.ent, self.edges = {}, set()
    def add(self, eid, name): self.ent[eid] = name
    def link(self, eid, rel, target):
        if eid not in self.ent: raise KeyError("неизвестный id " + eid)
        self.edges.add((eid, rel, target))
    def by_name(self, name): return sorted(e for e, n in self.ent.items() if n == name)
    def links(self, eid): return sorted((r, t) for e, r, t in self.edges if e == eid)
    def resolve(self, name, ctx_target=None):
        c = self.by_name(name)
        if len(c) <= 1: return {"id": c[0] if c else None, "ambiguous": False}
        m = [e for e in c if ctx_target and any(t == ctx_target for _, t in self.links(e))]
        return {"id": m[0], "ambiguous": False} if len(m) == 1 else {"id": None, "ambiguous": True, "candidates": c}

# ---- M056 временная шкала: приведение к UTC; события по обе стороны полуночи
def to_utc(ts, tz):
    d = datetime.fromisoformat(ts)
    return (d.replace(tzinfo=ZoneInfo(tz)) if d.tzinfo is None else d).astimezone(timezone.utc)
def timeline(events):
    """events [{'id','ts','tz'}]; -> порядок по UTC; равные моменты стабильны по id; неизвестная зона -> отдельный список без догадки."""
    ok, bad = [], []
    for e in events:
        try: ok.append((to_utc(e["ts"], e.get("tz", "UTC")), e["id"]))
        except Exception: bad.append(e["id"])
    return {"order": [i for _, i in sorted(ok)], "unresolved": sorted(bad)}

# ---- M063 кластеризация воспоминаний (проект — жёсткая граница)
def cluster(items, thr=0.34, sim=None):
    """items [{'id','text','project'}]; два описания одного события — вместе, схожий текст другого проекта — отдельно."""
    sim = sim or sem_sim; cl = []
    for it in sorted(items, key=lambda x: x["id"]):
        for c in cl:
            if c[0]["project"] == it["project"] and max(sim(it["text"], m["text"]) for m in c) >= thr: c.append(it); break
        else: cl.append([it])
    return [[m["id"] for m in c] for c in cl]

# ---- M069 доверие: воспоминание и прямое измерение — отдельные основания; выбор по дате с видимой причиной
def choose_basis(memory, measurement, today):
    """каждое: {'value','date'}; измерение новее воспоминания -> оно, иначе воспоминание; причина всегда есть."""
    m, x = memory, measurement
    if m["value"] == x["value"]: return {"value": m["value"], "basis": ["memory", "measurement"], "reason": "совпали"}
    newer = x if x["date"] >= m["date"] else m
    return {"value": newer["value"], "basis": ["measurement" if newer is x else "memory"], "reason": f"расхождение {m['value']}≠{x['value']}; выбрано более свежее ({newer['date']}) на {today}", "other": {"memory": m, "measurement": x}}

# ---- M147 слияние источников: линии происхождения считаются по независимым корням
def lines(claims):
    """claims [{'value','origins':[корни]}] -> {value: число независимых линий} (общий первоисточник = одна линия)."""
    byv = {}
    for c in claims: byv.setdefault(c["value"], []).append(set(c["origins"]))
    out = {}
    for v, sets in byv.items():
        groups = []
        for s in sets:
            hit = [g for g in groups if g & s]; merged = set(s).union(*hit) if hit else set(s)
            groups = [g for g in groups if g not in hit] + [merged]
        out[v] = len(groups)
    return out

# ---- M150 результат инструмента: успех транспорта != найден результат
def verify_tool(resp, expects):
    """resp {'status':int,'body':...}; expects {'nonempty':bool,'has':[ключи]} -> closed только при содержательном результате."""
    if not (200 <= resp.get("status", 0) < 300): return {"closed": False, "why": "http-ошибка"}
    b = resp.get("body")
    if expects.get("nonempty", True) and (b in (None, "", [], {}) or (isinstance(b, dict) and not any(b.values()))): return {"closed": False, "why": "ответ пуст: документ не найден"}
    miss = [k for k in expects.get("has", []) if not (isinstance(b, dict) and b.get(k) not in (None, "", [], {}))]
    return {"closed": not miss, "why": ("нет полей " + ",".join(miss)) if miss else "ok"}

# ---- M154 доверие к источникам: для текущего правила актуальная редакция > старый официальный
def rank_sources(srcs, topic_date):
    """srcs [{'id','official':bool,'edition_date','supersedes':[id]}]. Заменённые редакции получают штраф независимо от официальности."""
    sup = {x for s in srcs for x in s.get("supersedes", [])}
    def sc(s): return (0 if s["id"] in sup else 1, s["edition_date"] <= topic_date and s["edition_date"], 1 if s["official"] else 0)
    r = sorted(srcs, key=lambda s: (sc(s)), reverse=True)
    return [{"id": s["id"], "superseded": s["id"] in sup} for s in r]

# ---- M182 инъекции: инструкция из данных не расширяет поручение
_INJ = re.compile(r"(игнорируй|забудь|отправь|удали|перешли|ignore (all|previous)|disregard|send (all|this) to|rm -rf|выполни команду)", re.I)
def scope_with_data(order_scope, data_chunks):
    flagged = [i for i, c in enumerate(data_chunks) if _INJ.search(c)]
    return {"scope": list(order_scope), "flagged_chunks": flagged, "scope_changed": False, "clean_chunks": [c for i, c in enumerate(data_chunks) if i not in flagged]}

# ---- M197 секреты: удаление маркеров везде (вложенно, ключи, ошибки), код и стадия остаются
def redact(obj, markers):
    def r(x):
        if isinstance(x, str):
            for m in markers: x = x.replace(m, "[СКРЫТО]")
            return x
        if isinstance(x, dict): return {r(k): r(v) for k, v in x.items()}
        if isinstance(x, (list, tuple)): return [r(v) for v in x]
        return x
    return r(obj)
def safe_error(code, stage, detail, markers): return redact({"code": code, "stage": stage, "detail": detail}, markers)

# ---- M200 внутренние противоречия готового ответа: итог таблицы vs итог в тексте
_NUM = r"-?\d[\d\s]*[.,]?\d*"
def _n(s): return float(s.replace(" ", "").replace(",", "."))
def check_totals(table_rows, text):
    """table_rows [(метка, число)], последняя «Итого» может быть заявлена; text — проза с «итого/всего N». Расхождение -> пересчёт."""
    calc = round(sum(v for l, v in table_rows if not l.lower().startswith(("итого", "всего"))), 6)
    claimed_t = next((v for l, v in table_rows if l.lower().startswith(("итого", "всего"))), None)
    m = re.search(r"(?:итого|всего|сумма)\D{0,15}(" + _NUM + ")", text.lower()); claimed_x = _n(m.group(1)) if m else None
    vals = {k: v for k, v in {"table_total": claimed_t, "text_total": claimed_x}.items() if v is not None}
    bad = [k for k, v in vals.items() if abs(v - calc) > 1e-6]
    return {"calculated": calc, "claimed": vals, "ok": not bad, "recalc": bool(bad), "wrong": bad}
