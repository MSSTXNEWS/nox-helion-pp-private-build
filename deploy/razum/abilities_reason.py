# -*- coding: utf-8 -*-
"""Способности разума M (контур рассуждения): M001,M002,M003,M007,M009,M011,M012,M015,M016,M017,M019,M022,M024,M025,M029,M039,M041,M042.
Чистая логика, stdlib. Живые модели не вызываются (где нужны — HOLD(K1) в abilities_registry)."""
import ast, operator, re
from fractions import Fraction as F

# ---- M001 рабочая память хода
class WorkMem:
    """Область одного запроса. Значение хранится с единицей, именем исходной величины и версией входа; смена входа делает выводы stale."""
    def __init__(self, request_id, input_version):
        self.rid, self.ver, self._d = request_id, input_version, {}
    def put(self, name, value, unit, src):
        self._d[name] = {"value": value, "unit": unit, "src": src, "ver": self.ver}
    def get(self, name):
        e = self._d.get(name)
        if e is None: return {"status": "missing", "name": name}
        return dict(e, name=name, status="ok" if e["ver"] == self.ver else "stale")
    def set_input(self, version):
        self.ver = version
        return sorted(n for n, e in self._d.items() if e["ver"] != version)

# ---- M002/M007/M009 граф шагов, декомпозиция, контрфактика
class StepGraph:
    def __init__(self): self.deps, self.facts, self.stale = {}, set(), set()
    def fact(self, name): self.facts.add(name); self.deps.setdefault(name, set())
    def step(self, name, deps):
        self.deps[name] = set(deps)
    def dependents(self, base):
        out, ch = set(), True
        while ch:
            ch = False
            for n, d in self.deps.items():
                if n not in out and (base in d or d & out): out.add(n); ch = True
        return out
    def change(self, base):
        """M002: основание изменено -> зависимые помечены, независимая ветвь цела."""
        dep = self.dependents(base); self.stale |= dep
        return {"recompute": sorted(dep), "kept": sorted(n for n in self.deps if n not in dep and n != base)}
    def retract(self, premise):
        """M009: снять предпосылку -> зависимые на пересмотр, исходные факты сохранены."""
        r = self.change(premise); self.facts.discard(premise)
        return dict(r, facts=sorted(self.facts))
    def levels(self):
        """M007: независимые шаги на одном уровне, сверка — позже обоих."""
        lv, done = [], set(); rest = dict(self.deps)
        while rest:
            lvl = sorted(n for n, d in rest.items() if d <= done)
            if not lvl: raise ValueError("цикл в графе")
            lv.append(lvl); done |= set(lvl)
            for n in lvl: rest.pop(n)
        return lv

# ---- M011 / M003 арифметика и первый ошибочный шаг
_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.Pow: operator.pow}
def _ev(n):
    if isinstance(n, ast.Expression): return _ev(n.body)
    if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)): return F(str(n.value))
    if isinstance(n, ast.BinOp) and type(n.op) in _OPS:
        a, b = _ev(n.left), _ev(n.right)
        if isinstance(n.op, ast.Pow):
            if b.denominator != 1 or abs(b) > 64: raise ValueError("степень")
            return a ** int(b)
        return _OPS[type(n.op)](a, b)
    if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub): return -_ev(n.operand)
    raise ValueError("недопустимое выражение")
def calc(expr):
    expr = expr.replace("×", "*").replace("÷", "/").replace("−", "-").replace(",", ".").replace("^", "**")
    return _ev(ast.parse(expr.strip(), mode="eval"))
def check_equality(s):
    """'18 × 7 = 116' -> {ok, claimed, recomputed}. Пересчёт хранится."""
    lhs, rhs = s.rsplit("=", 1)
    got, claimed = calc(lhs), calc(rhs)
    return {"ok": got == claimed, "claimed": claimed, "recomputed": got, "expr": lhs.strip()}
def first_wrong_step(steps):
    """M003: первый ошибочный шаг, даже если итог верен."""
    for i, s in enumerate(steps):
        try:
            if not check_equality(s)["ok"]: return {"index": i, "step": s, "fix": check_equality(s)["recomputed"]}
        except Exception: return {"index": i, "step": s, "fix": None, "unparsed": True}
    return {"index": None}

# ---- M012 размерности
_U = {"m": ("L", F(1)), "cm": ("L", F(1, 100)), "mm": ("L", F(1, 1000)), "km": ("L", F(1000)),
      "s": ("T", F(1)), "min": ("T", F(60)), "h": ("T", F(3600)), "kg": ("M", F(1)), "g": ("M", F(1, 1000))}
class DimensionError(ValueError): pass
def qsum(items, to):
    """items [(value, unit)], результат в unit `to`; разная размерность -> DimensionError (регистрируется вызывающим)."""
    dim = _U[to][0]; tot = F(0)
    for v, u in items:
        if _U[u][0] != dim: raise DimensionError(f"{_U[u][0]} ({u}) + {dim} ({to})")
        tot += F(str(v)) * _U[u][1]
    return tot / _U[to][1]

# ---- M015 софизм post hoc (структурный вход)
def fallacy_check(arg):
    """arg {'claim':'cause','evidence':[{'kind':...}]}. Причинность держится только на временном совпадении -> недостающее звено."""
    kinds = {e["kind"] for e in arg.get("evidence", [])}
    if arg.get("claim") == "cause" and kinds <= {"temporal", "correlation"}:
        return {"fallacy": "post hoc", "missing": [k for k in ("mechanism", "control", "intervention") if k not in kinds]}
    return {"fallacy": None}

# ---- M016 противоречие условий дат
_DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
def date_conflicts(conds):
    """conds [(kind, day)] kind in before/after/only/not. Конфликт обнаруживается до выбора даты."""
    allowed = set(range(7))
    def s(k, d):
        i = _DAYS.index(d)
        return {"before": set(range(i)), "after": set(range(i + 1, 7)), "only": {i}, "not": set(range(7)) - {i}}[k]
    pairs = []
    for a in range(len(conds)):
        for b in range(a + 1, len(conds)):
            if not (s(*conds[a]) & s(*conds[b])): pairs.append([conds[a], conds[b]])
    for c in conds: allowed &= s(*c)
    return {"feasible": bool(allowed), "days": [_DAYS[i] for i in sorted(allowed)], "conflicts": pairs}

# ---- M017 бюджет мышления
def run_budget(stages, limit):
    """stages [(name, fn)], fn() -> (result, cost). После лимита: проверенная часть + расход + последний завершённый этап."""
    spent, done, last = 0, {}, None
    for name, fn in stages:
        if spent >= limit: return {"status": "budget_exhausted", "done": done, "spent": spent, "last_completed": last, "skipped": [n for n, _ in stages if n not in done]}
        r, c = fn(); spent += c; done[name] = r; last = name
    return {"status": "complete", "done": done, "spent": spent, "last_completed": last, "skipped": []}

# ---- M019 ранний выход
def early_exit(confirmed, unambiguous, new_fact_changes_decision=False):
    ok = bool(confirmed and unambiguous and not new_fact_changes_decision)
    return {"exit": ok, "reason": "подтверждён и однозначен" if ok else ("отменён: новый факт меняет решение" if new_fact_changes_decision else "нет подтверждения/однозначности")}

# ---- M022 зацикливание
class LoopDetector:
    def __init__(self): self.seen, self.data = {}, set()
    def step(self, check, data=()):
        d = frozenset(data); new = bool(d - self.data); self.data |= d
        key = (check, d)
        self.seen[key] = self.seen.get(key, 0) + 1
        if self.seen[key] >= 3 and not new: return {"loop": True, "next": "stop" if self.seen[key] >= 4 else "change_method"}
        return {"loop": False, "next": "continue"}

# ---- M024 допущения
class Assumptions:
    def __init__(self): self.a, self.c = {}, {}
    def assume(self, name): self.a[name] = True
    def conclude(self, concl, uses): self.c[concl] = set(uses)
    def drop(self, name):
        self.a[name] = False
        return {"count": self.count(), "affected": sorted(k for k, v in self.c.items() if name in v)}
    def count(self): return sum(1 for v in self.a.values() if v)

# ---- M025 подмена вопроса
_ATTR = {"срок": ("срок", "когда", "дат", "дн", "недел"), "цена": ("цен", "стоим", "сколько стоит", "eur", "руб", "$")}
def attr_of(text):
    t = text.lower(); hit = [a for a, st in _ATTR.items() if any(s in t for s in st)]
    return hit
def question_drift(question, answer):
    q, a = attr_of(question), attr_of(answer)
    if q and a and not (set(q) & set(a)): return {"ok": False, "action": "rework", "asked": q[0], "answered": a[0]}
    return {"ok": True}

# ---- M029 ограничения задачи
def constrained_pick(options, limits, key):
    """Вариант выше потолка исключается даже при лучшем key."""
    ok, out = [], []
    for o in options:
        v = [k for k, mx in limits.items() if o[k] > mx]
        (out if v else ok).append((o, v))
    best = max((o for o, _ in ok), key=lambda o: o[key], default=None)
    return {"chosen": best, "excluded": [(o["name"], v) for o, v in out]}

# ---- M039 атомизация утверждений
def atomize(sentence, verified):
    parts = [p.strip(" .") for p in re.split(r"\s+и\s+|;", sentence) if p.strip(" .")]
    return [{"claim": p, "status": "accepted" if p in verified else "open"} for p in parts]

# ---- M041/M042 fail-closed
class Chain:
    """Каждый обязательный сигнал: ok/fail/нет -> unknown. 'Полный успех' только при всех ok."""
    def __init__(self, required): self.req, self.sig = list(required), {}
    def report(self, name, ok): self.sig[name] = bool(ok)
    def status(self):
        st = {r: ("ok" if self.sig[r] else "fail") if r in self.sig else "unknown" for r in self.req}
        full = bool(st) and all(v == "ok" for v in st.values())   # пустой список проверок = не успех
        return {"links": st, "full_success": full, "may_claim_verified": full}
def conservative_final(claims, verifier_up):
    """Проверяющий недоступен -> утверждение об успешной проверке убрано, вывод помечен."""
    return [dict(c, verified=bool(c.get("verified")) and verifier_up, mark=None if verifier_up else "НЕ ПРОВЕРЕНО: проверяющий недоступен") for c in claims]
