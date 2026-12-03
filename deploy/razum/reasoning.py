# -*- coding: utf-8 -*-
"""Канон v10, примитивы рассуждения (код-инварианты поверх ответов моделей; веса не нужны, промптов-затычек нет).
Только stdlib, точная арифметика (Fraction). Закрывает NX10-RZN-007/009/013/014/015/019/005/006 (критерии — в tests/test_canon_reasoning.py).
Каждая функция возвращает структуру с полем-объяснением: что использовано и почему (для показа владельцу)."""
from fractions import Fraction
from datetime import datetime, timezone
import itertools

# ---- NX10-RZN-007: две временные оси (действует с / известно с) ----------------------------------------------
def _dt(x):
    if isinstance(x, datetime): d = x
    else: d = datetime.fromisoformat(str(x).replace("Z", "+00:00"))
    return d.replace(tzinfo=timezone.utc) if d.tzinfo is None else d.astimezone(timezone.utc)

def pick_edition(editions, as_of, known_at):
    """editions: [{id,label,effective_from,recorded_at}]. Берём редакции с effective_from<=as_of И recorded_at<=known_at
    (граница включительна: «ровно 8 февраля 00:00» уже знает), из них — с самой поздней effective_from (tie: recorded_at).
    Поправка с будущей датой регистрации в исторический запрос о состоянии знаний не попадает. -> dict(used, hidden, why)."""
    a, k = _dt(as_of), _dt(known_at)
    ok = [e for e in editions if _dt(e["effective_from"]) <= a and _dt(e["recorded_at"]) <= k]
    hidden = [e["id"] for e in editions if _dt(e["effective_from"]) <= a and _dt(e["recorded_at"]) > k]
    if not ok:
        return {"used": None, "hidden_future_registered": hidden, "why": "HOLD: нет редакции, действовавшей и известной на эти даты"}
    e = max(ok, key=lambda e: (_dt(e["effective_from"]), _dt(e["recorded_at"])))
    why = f"редакция {e['id']}: действует с {e['effective_from']}, зарегистрирована {e['recorded_at']}; запрос as_of={a.isoformat()}, known_at={k.isoformat()}"
    if hidden: why += f"; не показана (зарегистрирована позже знаний): {', '.join(hidden)}"
    return {"used": e, "label": e.get("label"), "hidden_future_registered": hidden, "why": why}

# ---- NX10-RZN-014: уточняющий вопрос только если меняется решение ---------------------------------------------
def answer_robust(values, decide):
    """values — допустимые значения неопределённого параметра; decide(v)->решение (hashable или (решение, детали)).
    Все решения совпали -> отвечаем без вопроса. Иначе -> все ветви + ОДИН вопрос о параметре."""
    out = {v: decide(v) for v in values}
    key = lambda r: r[0] if isinstance(r, tuple) else r
    if len({key(r) for r in out.values()}) <= 1:
        return {"ask": False, "decision": key(next(iter(out.values()))), "per_value": out, "questions": 0}
    return {"ask": True, "branches": out, "questions": 1, "question": "уточните значение параметра: " + ", ".join(map(str, values))}

def enough_parts(counts, need):
    """«Хватит ли на need?» при неизвестном числе деталей counts. -> ответ да/нет и остаток по значениям."""
    return answer_robust(counts, lambda c: (("да" if c >= need else "нет"), c - need if c >= need else None))

# ---- NX10-RZN-009: объединение долей по исходным знаменателям ------------------------------------------------
def pool_rates(groups):
    """groups: [{'name','successes','trials'}] или [{'name','rate'(%)}] без trials. Общая доля = Σуспехов/Σпопыток (не среднее процентов).
    Нет знаменателя хотя бы у одной группы -> UNDEFINED + список недостающих (число не подставляется)."""
    miss = [g.get("name", f"#{i}") for i, g in enumerate(groups) if g.get("trials") in (None, 0) or g.get("successes") is None]
    if miss:
        return {"status": "UNDEFINED", "missing_denominators": miss, "value": None,
                "why": "общая доля не определена без числа попыток: " + ", ".join(miss)}
    s, t = sum(g["successes"] for g in groups), sum(g["trials"] for g in groups)
    f = Fraction(s, t)
    return {"status": "OK", "fraction": f, "formula": f"{s}/{t}" + (f" = {f.numerator}/{f.denominator}" if f.denominator != t else ""),
            "percent": round(float(f) * 100, 2), "value": float(f),
            "naive_mean_of_percents_NOT_used": round(sum(100 * g["successes"] / g["trials"] for g in groups) / len(groups), 2)}

# ---- NX10-RZN-013: код причины неопределённости, доказанная часть сохраняется --------------------------------
def reconcile(claims, expected_slots=()):
    """claims: [{'slot','source','value','primary':bool}]. Статусы слота: CONFIRMED (>=2 источника, одно значение), SINGLE (один источник),
    CONTRADICTED (разные значения; все пары источник/значение сохранены; сходство формулировок НЕ разрешает конфликт),
    MISSING (слот ожидался, утверждений нет). Итоговое одно число при CONTRADICTED отсутствует (final=None)."""
    slots = {}
    for c in claims: slots.setdefault(c["slot"], []).append(c)
    for s in expected_slots: slots.setdefault(s, [])
    out = {}
    for s, cs in slots.items():
        pairs = [(c["source"], c["value"]) for c in cs]
        vals = {str(c["value"]) for c in cs}
        if not cs: out[s] = {"status": "MISSING", "pairs": [], "final": None, "reason": "нет ни одного утверждения"}
        elif len(vals) > 1:
            out[s] = {"status": "CONTRADICTED", "pairs": pairs, "final": None,
                      "reason": "расхождение между " + ("первичными " if all(c.get("primary") for c in cs) else "") + "источниками без объяснения"}
        elif len({c["source"] for c in cs}) >= 2: out[s] = {"status": "CONFIRMED", "pairs": pairs, "final": cs[0]["value"], "reason": "согласие независимых источников"}
        else: out[s] = {"status": "SINGLE", "pairs": pairs, "final": cs[0]["value"], "reason": "одно основание"}
    return out

# ---- NX10-RZN-019: процентные пункты vs проценты --------------------------------------------------------------
def pp_vs_percent(a, b):
    """Доля выросла с a% до b%. -> абсолютная (п.п.) и относительная (% к базе a); база 0 -> относительное не определено."""
    a, b = Fraction(str(a)), Fraction(str(b))
    pp = b - a
    r = {"pp": float(pp), "pp_text": f"{'+' if pp >= 0 else ''}{float(pp):g} процентных пунктов", "formula_pp": f"{b} − {a}"}
    if a == 0:
        r.update(relative=None, relative_text="относительное изменение к нулевой базе не определено", formula_rel="(b−a)/a, a=0")
    else:
        rel = pp / a * 100
        r.update(relative=float(rel), relative_text=f"{'+' if rel >= 0 else ''}{float(rel):g}% относительно исходных {float(a):g}%", formula_rel=f"({b} − {a}) / {a} × 100")
    return r

# ---- NX10-RZN-015: срок с ограничением исполнителей и зависимостей ------------------------------------------
def schedule(durations, deps=(), workers=1):
    """durations {name: мин}; deps [(a,b)] = b после a. -> минимальный срок, старты, критический путь без ограничений и «лишние минуты».
    Цикл -> ошибка с путём, плана/срока нет. Точный перебор порядков (<=8 задач), иначе список-эвристика (помечено)."""
    names = list(durations); pre = {n: set() for n in names}
    for a, b in deps: pre[b].add(a)
    cyc = _cycle(names, pre)
    if cyc: return {"status": "CYCLE", "cycle": cyc, "makespan": None, "plan": None, "why": "цикл зависимостей: " + "→".join(cyc)}
    # критический путь без ограничения исполнителей
    fin = {}
    def f(n):
        if n not in fin: fin[n] = max([f(p) for p in pre[n]] + [0]) + durations[n]
        return fin[n]
    cp = max(f(n) for n in names)
    def run(order):
        free = [0] * workers; st = {}; en = {}
        for n in order:
            ready = max([en[p] for p in pre[n]] + [0])
            w = min(range(workers), key=lambda i: max(free[i], ready))
            st[n] = max(free[w], ready); en[n] = st[n] + durations[n]; free[w] = en[n]
        return max(en.values()), st
    exact = len(names) <= 8
    if exact:
        best = None
        for perm in itertools.permutations(names):
            pos = {n: i for i, n in enumerate(perm)}
            if any(pos[p] > pos[n] for n in names for p in pre[n]): continue
            m, st = run(perm)
            if best is None or m < best[0]: best = (m, st)
        m, st = best
    else:
        order = sorted(names, key=lambda n: -f(n)); done, seq = set(), []
        while len(seq) < len(names):
            n = next(x for x in order if x not in done and pre[x] <= done); seq.append(n); done.add(n)
        m, st = run(seq)
    extra = m - cp
    return {"status": "OK", "makespan": m, "starts": st, "critical_path_unbounded": cp, "extra_minutes": extra, "exact": exact,
            "why": f"срок {m} мин; без ограничения исполнителей {cp} мин; +{extra} мин из-за {workers} исполн." if extra else f"срок {m} мин = критический путь"}

def _cycle(names, pre):
    color, stack = {}, []
    def dfs(n):
        color[n] = 1; stack.append(n)
        for p in sorted(pre[n]):   # ребро p -> n; идём назад по предшественникам
            if color.get(p) == 1: return stack[stack.index(p):] + [p]
            if p not in color:
                r = dfs(p)
                if r: return r
        stack.pop(); color[n] = 2
    for n in names:
        if n not in color:
            r = dfs(n)
            if r: return list(reversed(r))
    return None

# ---- NX10-RZN-005/006: байесовское обновление в шансах, семейство источников считается один раз -------------------
class Evidence:
    """Журнал свидетельств. add(id, lr, retells=None): пересказ (retells=id источника) входит в семейство корня и вклада не даёт.
    lr=None -> качественный статус, вероятность не выдумывается. revoke(id) идемпотентен; значение пересчитывается из действующих
    корней; прежние оценки хранятся как история (history)."""
    def __init__(self, prior):
        self.prior = Fraction(prior); self.items = {}; self.history = []; self._snap("init")
    def _root(self, i):
        seen = set()
        while self.items[i]["retells"] and i not in seen:
            seen.add(i); i = self.items[i]["retells"]
        return i
    def add(self, eid, lr=None, retells=None):
        if eid in self.items: return self
        self.items[eid] = {"lr": None if lr is None else Fraction(lr), "retells": retells, "revoked": False}
        self._snap(f"add {eid}"); return self
    def revoke(self, eid):
        it = self.items.get(eid)
        if not it or it["revoked"]: return False       # повтор отзыва: без изменений, без новой ревизии
        it["revoked"] = True; self._snap(f"revoke {eid}"); return True
    def _active_roots(self):
        roots = {}
        for i, it in self.items.items():
            r = self._root(i)
            if self.items[r]["revoked"] or it["revoked"] and r == i: continue   # корень отозван -> и пересказы мертвы
            if i == r: roots[r] = it
        return roots
    def probability(self):
        roots = self._active_roots()
        if any(it["lr"] is None for it in roots.values()):
            return None
        odds = self.prior / (1 - self.prior)
        for it in roots.values(): odds *= it["lr"]
        return odds / (1 + odds)
    def status(self):
        roots = self._active_roots()
        unk = [r for r, it in roots.items() if it["lr"] is None]
        return {"p": self.probability(), "nonzero_contributions": [r for r, it in roots.items() if it["lr"] not in (None, 1)],
                "qualitative_only": unk, "note": "LR неизвестен -> только качественный статус" if unk else ""}
    def _snap(self, why):
        self.history.append({"rev": len(self.history), "why": why, "p": self.probability()})
