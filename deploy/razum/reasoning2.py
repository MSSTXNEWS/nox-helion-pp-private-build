# -*- coding: utf-8 -*-
"""Канон v10, P1: примитивы рассуждения, часть 2 (код-инварианты, веса не нужны). Только stdlib, точная арифметика.
NX10-RZN-003 pick_test | -004 min_conflicts | -008 duration | -010 interval_check | -011 standardize | -012 scm_query/do_from_data
-016 regret_choice | -021 remaining_length | -022 check_premise | -002 span_roots. Тесты: tests/test_canon_p1_reasoning.py"""
import itertools, re
from datetime import datetime, timezone
from fractions import Fraction as F

def _F(x): return x if isinstance(x, F) else F(str(x).replace(",", "."))

# ---- RZN-003: первый проверяющий тест, различающий гипотезы, в бюджете ---------------------------------------
def pick_test(hyps, tests, budget):
    """hyps {H:{test:outcome}}; tests {test:cost}. Тест различающий, если прогнозы гипотез по нему не все равны. Берём самый дешёвый
    доступный различающий (ничья: больше классов исходов). Нет такого — «неразличимы», потрачено 0, гипотезы открыты."""
    best = None
    for t, cost in tests.items():
        outs = {}
        for h, pred in hyps.items():
            if t in pred: outs.setdefault(pred[t], []).append(h)
        if len(outs) < 2 or cost > budget: continue
        key = (cost, -len(outs), t)
        if best is None or key < best[0]: best = (key, t, outs)
    if not best:
        return {"chosen": None, "spent": 0, "open": sorted(hyps), "why": "по этому бюджету неразличимы"}
    _, t, outs = best
    return {"chosen": t, "spent": tests[t], "expected": {o: sorted(hs) for o, hs in outs.items()}, "open": sorted(hyps),
            "why": f"тест {t} разводит гипотезы и укладывается в бюджет {budget}"}

# ---- RZN-004: минимальный конфликт линейных условий над x ---------------------------------------------------
def _bounds(cs):
    lo = hi = None   # (значение, строгая)
    for _, op, v in cs:
        v = _F(v)
        if op in (">=", ">", "="):
            c = (v, op == ">")
            if lo is None or c[0] > lo[0] or (c[0] == lo[0] and c[1]): lo = c
        if op in ("<=", "<", "="):
            c = (v, op == "<")
            if hi is None or c[0] < hi[0] or (c[0] == hi[0] and c[1]): hi = c
    return lo, hi

def _feasible(cs):
    lo, hi = _bounds(cs)
    if lo is None or hi is None: return True
    return lo[0] < hi[0] or (lo[0] == hi[0] and not lo[1] and not hi[1])

def _example(cs):
    lo, hi = _bounds(cs)
    if lo and not lo[1]: return lo[0]
    if hi and not hi[1]: return hi[0]
    if lo and hi: return (lo[0] + hi[0]) / 2
    if lo: return lo[0] + 1
    if hi: return hi[0] - 1
    return F(0)

def min_conflicts(cons):
    """cons [(имя, op, значение)] над одной переменной. -> все ВКЛЮЧИТЕЛЬНО-минимальные несовместимые наборы + что даёт снятие каждого."""
    names = [c[0] for c in cons]; by = {c[0]: c for c in cons}
    if _feasible(cons): return {"conflicts": [], "feasible": True, "example": _example(cons)}
    mus = []
    for r in range(1, len(cons) + 1):
        for sub in itertools.combinations(names, r):
            if any(set(m) <= set(sub) for m in mus): continue
            if not _feasible([by[n] for n in sub]): mus.append(sub)
    rel = {}
    for m in mus:
        for n in m:
            rest = [c for c in cons if c[0] != n]
            rel[n] = {"feasible": _feasible(rest), "example": _example(rest) if _feasible(rest) else None}
    return {"conflicts": [sorted(m) for m in mus], "feasible": False, "if_removed": rel}

# ---- RZN-008: длительность при смене смещения часов -----------------------------------------------------------
_OFF = re.compile(r"(Z|[+-]\d{2}:?\d{2})$")
def duration(start, end):
    """Метки с явными смещениями -> UTC и секунды. Без смещения (только «02:30») точная длительность не выводится."""
    for s in (start, end):
        if not _OFF.search(str(s).strip()):
            return {"status": "UNDEFINED", "seconds": None, "why": "нет смещения/UTC у метки %r: нужны смещения или однозначные UTC-метки" % (s,)}
    p = lambda s: datetime.fromisoformat(s.strip().replace("Z", "+00:00"))
    a, b = p(start), p(end)
    return {"status": "OK", "seconds": int((b - a).total_seconds()), "utc": (a.astimezone(timezone.utc).strftime("%H:%M"), b.astimezone(timezone.utc).strftime("%H:%M")),
            "local": (a.strftime("%H:%M%z"), b.strftime("%H:%M%z")), "why": "интервал считается по UTC; исходные смещения сохранены для объяснения"}

# ---- RZN-010: интервал с допуском против порога ------------------------------------------------------------------
UNITS = {"m": F(1), "cm": F(1, 100), "mm": F(1, 1000), "км": F(1000), "м": F(1), "см": F(1, 100), "мм": F(1, 1000), "km": F(1000),
         "kg": F(1), "g": F(1, 1000), "кг": F(1), "г": F(1, 1000)}
def interval_check(items, limit, unit, op="<="):
    """items [(значение, допуск, ед.)]; сумма в базовой единице; op '<=' или '>='. -> выполнено / нарушено / не определено."""
    lo = hi = F(0)
    for v, tol, u in items:
        k = UNITS[u]; lo += (_F(v) - _F(tol)) * k; hi += (_F(v) + _F(tol)) * k
    L = _F(limit) * UNITS[unit]
    if op == "<=": st = "выполнено" if hi <= L else "нарушено" if lo > L else "не определено"
    else: st = "выполнено" if lo >= L else "нарушено" if hi < L else "не определено"
    c = UNITS[unit]
    return {"status": st, "interval": (float(lo / c), float(hi / c)), "unit": unit, "limit": float(_F(limit)),
            "why": "порог сравнивается с интервалом суммы, а не с номиналом"}

# ---- RZN-011: сырые и стандартизованные доли --------------------------------------------------------------------
def standardize(groups, weights=None):
    """groups {группа:{арм:(успехи,n)}}; weights {группа:вес} задаёт владелец. Без весов стандарт не придумывается."""
    arms = sorted({a for g in groups.values() for a in g})
    raw = {a: F(sum(g[a][0] for g in groups.values()), sum(g[a][1] for g in groups.values())) for a in arms}
    within = {gn: {a: F(g[a][0], g[a][1]) for a in arms} for gn, g in groups.items()}
    out = {"raw": {a: float(v) for a, v in raw.items()}, "within": {gn: {a: float(v) for a, v in w.items()} for gn, w in within.items()}}
    if not weights:
        out.update(standardized=None, status="условно", why="стандарт весов не задан: показаны сырые и погрупповые значения"); return out
    tw = sum(_F(w) for w in weights.values())
    std = {a: sum(_F(weights[gn]) * within[gn][a] for gn in groups) / tw for a in arms}
    out["standardized"] = {a: float(v) for a, v in std.items()}
    if len(arms) == 2:
        a, b = arms; dr, ds = raw[a] - raw[b], std[a] - std[b]
        out["raw_diff_pp"] = float(dr * 100); out["std_diff_pp"] = float(ds * 100)
        out["reversal"] = (dr > 0) != (ds > 0) and dr != 0 and ds != 0
    out["status"] = "OK"; return out

# ---- RZN-012: наблюдение vs вмешательство (малая SCM) -----------------------------------------------------------
def scm_query(exo, eqs, target, evidence=None, do=None):
    """exo {U:{знач:вероятность}}; eqs [(переменная, f(env))] по порядку; do {X:знач} заменяет только уравнение X."""
    evidence = evidence or {}; do = do or {}; num = den = F(0)
    names = list(exo)
    for vals in itertools.product(*[list(exo[n].items()) for n in names]):
        env = {n: v for n, (v, _) in zip(names, vals)}; p = F(1)
        for _, (_, pr) in zip(names, vals): p *= _F(pr)
        for var, f in eqs: env[var] = do[var] if var in do else f(env)
        if all(env[k] == v for k, v in evidence.items()):
            den += p
            if env[target[0]] == target[1]: num += p
    return None if den == 0 else num / den

def do_from_data(obs_pairs, models, x, y=1):
    """Нет уравнений: среди моделей, совместимых с наблюдаемым носителем (X,Y), ответы на do(X=x) расходятся -> не определено."""
    sup = set(obs_pairs); ans = {}
    for name, (exo, eqs) in models.items():
        seen = set(); names = list(exo)
        for vals in itertools.product(*[list(exo[n]) for n in names]):
            env = dict(zip(names, vals))
            for var, f in eqs: env[var] = f(env)
            seen.add((env["X"], env["Y"]))
        if seen == sup: ans[name] = scm_query(exo, eqs, ("Y", y), do={"X": x})
    if len(set(ans.values())) == 1: return {"status": "OK", "value": next(iter(ans.values())), "compatible": sorted(ans)}
    return {"status": "UNDEFINED", "answers_by_compatible_model": ans, "why": "модели совместимы с наблюдениями, но дают разные do-ответы"}

# ---- RZN-016: сожаление по сценариям -------------------------------------------------------------------------------
def regret_choice(costs, criterion="minimax_regret", probs=None):
    """costs {план:{сценарий:затраты}}. minimax_regret | worst_cost | expected (нужны вероятности, иначе не определено)."""
    scs = sorted({s for c in costs.values() for s in c}); best = {s: min(c[s] for c in costs.values()) for s in scs}
    reg = {p: {s: c[s] - best[s] for s in scs} for p, c in costs.items()}
    out = {"criterion": criterion, "best_by_scenario": best, "regret": reg}
    if criterion == "expected":
        if not probs: return dict(out, status="UNDEFINED", why="вероятности не заданы; угадывать их для развязки нельзя")
        sc = {p: sum(_F(probs[s]) * c[s] for s in scs) for p, c in costs.items()}
    elif criterion == "worst_cost": sc = {p: max(c.values()) for p, c in costs.items()}
    else: sc = {p: max(r.values()) for p, r in reg.items()}
    m = min(sc.values()); win = sorted(p for p, v in sc.items() if v == m)
    return dict(out, status="OK", score=sc, chosen=win, tie=len(win) > 1, why=("равноправны, развязки по вероятности нет" if len(win) > 1 else "единственный минимум"))

# ---- RZN-021 / RZN-022: нормализованные величины и ложная предпосылка -------------------------------------------
_W = {"один": 1, "одна": 1, "uno": 1, "una": 1, "one": 1, "два": 2, "две": 2, "dos": 2, "two": 2, "три": 3, "tres": 3, "three": 3}
_Q = re.compile(r"(\d+(?:[.,]\d+)?)\s*(мм|см|м|mm|cm|m)(?![\wа-я])", re.I)
_CUT = re.compile(r"обрез|отрез|descart|recort|cut|trim", re.I)
def remaining_length(text):
    """Узкая грамматика: «N катушек по L … и C обрезка» / «se descartan C de N bobinas de L cada una» -> остаток в метрах (Fraction)."""
    t0 = re.sub(r"cada\s+una?|каждая|каждый|each", " ", text.lower())
    hits = [(m.start(), _W[m.group(0)]) for m in re.finditer(r"(?<!\w)(" + "|".join(_W) + r")(?!\w)", t0)]
    cnt = min(hits)[1] if hits else None
    qs = [(m.start(), _F(m.group(1)) * UNITS[m.group(2).lower()], m.group(0)) for m in _Q.finditer(text)]
    if cnt is None or len(qs) != 2: return {"status": "UNDEFINED", "why": "не распознано количество или две длины"}
    cut_i = next((i for i, q in enumerate(qs) if _CUT.search(text[max(0, q[0] - 30):q[0] + 30]) and
                  (i == 1 and re.search(r"\bи\b|\by\b|;", text[qs[0][0]:qs[1][0]]) or i == 0 and re.search(r"descart|recort", text[:qs[0][0]], re.I))), None)
    if cut_i is None: return {"status": "UNDEFINED", "why": "не найдено, какая величина — обрезок"}
    each, cut = qs[1 - cut_i][1], qs[cut_i][1]
    left = cnt * each - cut
    return {"status": "OK", "meters": left, "cm": left * 100, "parts": {"count": cnt, "each": qs[1 - cut_i][2], "cut": qs[cut_i][2]}}

def check_premise(a, b, claimed_b_minus_a):
    """Ложная предпосылка («в B на 3 больше»): исправить направление по данным, ответить на допустимое, причину не выдумывать."""
    if a is None or b is None:
        known = {k: v for k, v in (("A", a), ("B", b)) if v is not None}
        return {"status": "NEED", "confirmed": known, "need": [k for k, v in (("A", a), ("B", b)) if v is None], "total": None,
                "premise": "не проверена: нет второго числа"}
    d = b - a; ok = d == claimed_b_minus_a
    return {"status": "OK", "premise_true": ok, "actual_b_minus_a": d, "total": a + b, "cause": "по этим данным неизвестна",
            "correction": None if ok else f"B на {abs(d)} {'больше' if d > 0 else 'меньше'} A"}

# ---- RZN-002: происхождение числа по диапазону текста -----------------------------------------------------------
_REF = re.compile(r"(?:по|según|per|from|by)\s+([A-ZА-Я]\w*)", re.I)
_NU = re.compile(r"(\d+(?:[.,]\d+)?)\s*(секунд\w*|сек|с|s|минут\w*|мин|min)\b", re.I)
def _sec(v, u):
    u = u.lower(); return _F(v) * (60 if u.startswith(("мин", "min")) else 1)

def span_roots(docs):
    """docs {имя:текст}. Число, повторённое по ссылке на другой документ (в т.ч. в другой единице), наследует его корень; иное — собственный.
    -> {имя:[{value_s, roots, span}]}, независимые замеры (значения с собственным корнем)."""
    own = {}
    for n, t in docs.items(): own[n] = {_sec(*m.groups()) for m in _NU.finditer(t)}
    res = {}; runs = {}
    for n, t in docs.items():
        cites = {r for r in _REF.findall(t) if r in docs and r != n}; items = []
        for m in _NU.finditer(t):
            v = _sec(*m.groups()); src = [c for c in cites if v in own[c]]
            roots = sorted(src) if src else [n]
            items.append({"value_s": float(v), "roots": roots, "span": (m.start(), m.end())})
            if not src: runs.setdefault(n, set()).add(float(v))
        res[n] = items
    return {"claims": res, "independent_runs": {n: sorted(v) for n, v in runs.items()}, "averaged": None}
