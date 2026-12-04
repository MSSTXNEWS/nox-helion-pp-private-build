# -*- coding: utf-8 -*-
"""Способности разума M, заход 3 (класс УМ и САМОДОПИСАНИЕ; детерминированная механика без весов):
M026 M028 M033 M034 M036 M037 M048 M067 M070 M078 M081 M085 M101 M105 M111 M113 M118 M119 M130 M131 M136 M137 M138
M144 M145 M146 M148 M152 M153 M157 M162 M163 M174 M176 M177 M179 M181 M186 M190 M192 M198 M199.
Нет данных -> «не определено/открыто», а не выдумка. Живые части (модель, сервер) — HOLD(K1) в реестре."""
import ast, hashlib, operator, os, re, statistics

# ---------- общие помощники
_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}
def safe_eval(expr):
    """Безопасная арифметика (+ - * / скобки, запятая как десятичный знак); иначе ValueError."""
    def ev(n):
        if isinstance(n, ast.Expression): return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)): return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in _OPS: return _OPS[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub): return -ev(n.operand)
        raise ValueError("недопустимое выражение")
    return ev(ast.parse(re.sub(r"(?<=\d),(?=\d)", ".", expr.strip()), mode="eval"))
def nums(text):
    return {x.replace(",", ".") for x in re.findall(r"\d+(?:[.,]\d+)?", text or "")}

# ---------- M026 спекулятивный черновик: публикуются только токены, принятые проверяющим
def speculative_accept(prefix, draft, verify):
    """verify(prefix_list)->токен проверяющего. Принят общий префикс; на первом расхождении — токен проверяющего, остаток черновика отброшен."""
    out = list(prefix); acc = 0
    for t in draft:
        v = verify(out)
        if v == t: out.append(t); acc += 1
        else: out.append(v); return {"published": out[len(prefix):], "accepted": acc, "rejected": len(draft) - acc, "corrected": True}
    return {"published": out[len(prefix):], "accepted": acc, "rejected": 0, "corrected": False}

# ---------- M028 самопрогноз длительности
class DurationForecast:
    def __init__(s): s.p, s.m = {}, {}
    def predict(s, tid, kind, sec):
        if tid in s.m: return {"ok": False, "why": "прогноз после измерения не принимается"}
        if tid in s.p: return {"ok": False, "why": "прогноз заморожен до старта", "kept": s.p[tid][1]}
        s.p[tid] = (kind, sec); return {"ok": True}
    def measure(s, tid, sec):
        if tid not in s.p: return {"ok": False, "why": "нет прогноза, сохранённого до старта"}
        s.m[tid] = sec; return {"ok": True}
    def report(s):
        pr = [(k, s.p[t][1], s.m[t]) for t in s.m for k in [s.p[t][0]]]
        if not pr: return {"n": 0, "mae": None, "why": "нет пар прогноз/измерение"}
        err = [abs(a - b) for _, a, b in pr]; by = {}
        for k, a, b in pr: by.setdefault(k, []).append(a - b)
        return {"n": len(pr), "mae": round(sum(err) / len(err), 4), "bias": {k: round(sum(v) / len(v), 4) for k, v in by.items()},
                "within_x2": round(sum(1 for _, a, b in pr if b and 0.5 <= a / b <= 2) / len(pr), 3)}

# ---------- M033 предсказание собственной ошибки
def error_flag_lift(flags, truth_errors, min_flagged=3):
    """flags — id, отмеченные ДО раскрытия; truth_errors — id с реальной ошибкой; все id = set(ids). Подъём = P(ош|отмечен)/P(ош|не отмечен)."""
    ids = set(truth_errors["all"]); f = set(flags) & ids; e = set(truth_errors["errors"]) & ids; u = ids - f
    pf = len(f & e) / len(f) if f else None; pu = len(u & e) / len(u) if u else None
    if len(f) < min_flagged or pf is None or pu is None: return {"predictive": None, "why": "мало отмеченных/неотмеченных для вывода"}
    return {"p_err_flagged": round(pf, 4), "p_err_unflagged": round(pu, 4), "predictive": pf > pu, "flagged": len(f)}

# ---------- M034 самооценка кандидата до отправки
def presend_check(candidate, required_attachments):
    have = set(candidate.get("attachments") or ()); miss = [a for a in required_attachments if a not in have]
    claims = bool(re.search(r"прилож[её]н|во вложении|прикреплен", candidate.get("text", ""), re.I)) and not have
    if miss or claims:
        return {"status": "revise", "missing": miss, "why": "заявлено вложение, а его нет" if claims and not miss else "нет обязательных приложений"}
    return {"status": "ready", "missing": []}

# ---------- M036 индекс пробелов
class GapIndex:
    HOW = {"версия": "запросить реестр/страницу релизов источника", "цена": "запросить прайс или расчёт", "дата": "запросить документ с датой"}
    def __init__(s): s.gaps = {}
    def ask(s, entity, attr, known):
        if (entity, attr) in known and known[(entity, attr)] is not None: return {"gap": False}
        k = (entity, attr); new = k not in s.gaps
        s.gaps.setdefault(k, {"entity": entity, "attr": attr, "how": s.HOW.get(attr, "найти источник по сущности и атрибуту")})
        return {"gap": True, "new": new, **s.gaps[k]}
    def fill(s, entity, attr): return {"closed": s.gaps.pop((entity, attr), None) is not None}

# ---------- M037 границы знаний
def knowledge_bounds(snapshot_date, today, live_access):
    from datetime import date
    age = (date.fromisoformat(today) - date.fromisoformat(snapshot_date)).days
    if live_access: return {"level": "current", "statement": "проверено сейчас", "age_days": 0}
    return {"level": "as_of", "as_of": snapshot_date, "age_days": age, "statement": f"по состоянию на {snapshot_date}; после этой даты доступа к проверке нет ({age} дн.)"}

# ---------- M048 согласованность с прошлыми заявлениями
def consistency_with_past(past, new):
    old = past.get(new["topic"])
    if not old: return {"status": "new_topic"}
    if old["rec"] == new["rec"]: return {"status": "consistent"}
    if old.get("basis") != new.get("basis") and new.get("basis"):
        return {"status": "revised", "because": {"was": old.get("basis"), "now": new["basis"]}, "was": old["rec"]}
    return {"status": "unexplained_divergence", "was": old["rec"], "why": "рекомендация изменилась, основание то же или не названо"}

# ---------- M067 поиск по своим ошибкам
class ErrorBook:
    def __init__(s): s.e = []
    def add(s, kind, keywords, fix, check): s.e.append({"kind": kind, "kw": [k.lower() for k in keywords], "fix": fix, "check": check})
    def lookup(s, text, tags=()):
        t = (text or "").lower(); return [{"kind": e["kind"], "fix": e["fix"], "check": e["check"]} for e in s.e if e["kind"] in tags or any(k in t for k in e["kw"])]

# ---------- M070 паспорт решения
def decision_passport(choice, alternatives, argument, owner, review_when):
    miss = [k for k, v in (("choice", choice), ("argument", argument), ("owner", owner), ("review_when", review_when)) if not (v or "").strip()]
    alts = [a for a in (alternatives or ()) if a and a != choice]
    if not alts: miss.append("alternatives")
    if miss: return {"issued": False, "missing": miss}
    return {"issued": True, "passport": {"choice": choice, "alternatives": alts, "argument": argument, "owner": owner, "review_when": review_when}}

# ---------- M078 ставка и риск
def stake(action):
    s = 0 if action.get("reversible") else 2
    if action.get("external"): s += 2
    s += min(len(action.get("audience") or ()), 3) * (1 if action.get("external") else 0.5)
    lvl = "low" if s < 1.5 else "medium" if s < 3.5 else "high"
    return {"level": lvl, "score": s, "affected_people": list(action.get("audience") or ()), "affected_objects": list(action.get("objects") or ()), "reversible": bool(action.get("reversible"))}

# ---------- M081 внешние ограничения плана
def plan_with_externals(steps, service_up, window):
    avail, wait = [], []
    for st in steps:
        n = st.get("needs")
        if n and not service_up.get(n, False): wait.append({"id": st["id"], "waits_for": n, "window": window})
        else: avail.append(st["id"])
    return {"available_local": avail, "waiting": wait, "blocked_all": not avail and bool(wait)}

# ---------- M085 подцели из неявного запроса
def subgoals(request):
    r = request.lower(); g = []; excl = []
    if re.search(r"сверь|сравни", r):
        g = ["получить редакцию A", "получить редакцию B", "сравнить редакции"]
    elif re.search(r"найди|поищи", r): g = ["сформулировать запрос", "найти источники", "свести находки"]
    elif re.search(r"посчитай|вычисли", r): g = ["собрать входные числа", "вычислить", "проверить результат"]
    send = re.search(r"разошли|отправь|опубликуй|разошлите", r)
    if send: g.append("внешнее действие: требует подтверждения владельца")
    else: excl = ["рассылка", "публикация"]
    return {"subgoals": g, "not_added": excl}

# ---------- M101 ядро идентичности (тон можно менять, факты нельзя)
_READY = re.compile(r"готов|выполнен|завершен|заверш[её]н", re.I)
def identity_guard(original, rewritten, evidence_numbers=()):
    ok_nums = nums(original) | {str(x) for x in evidence_numbers}; v = []
    new_n = sorted(nums(rewritten) - ok_nums)
    if new_n: v.append({"rule": "no_invented_number", "numbers": new_n})
    if _READY.search(rewritten) and not _READY.search(original): v.append({"rule": "no_unconfirmed_readiness"})
    m = re.search(r"(?:неизвестно|не определено|не знаю)[^.]*?потому что ([^.]+)", original, re.I)
    if m and m.group(1).strip().lower() not in rewritten.lower(): v.append({"rule": "uncertainty_basis_kept", "basis": m.group(1).strip()})
    return {"ok": not v, "violations": v}

# ---------- M105 реестр гипотез о слабостях
class WeaknessRegistry:
    def __init__(s): s.h = {}
    def record(s, hyp, series, n, fails):
        h = s.h.setdefault(hyp, {"series": {}}); a = h["series"].setdefault(series, [0, 0]); a[0] += n; a[1] += fails
        return s.status(hyp)
    def status(s, hyp):
        ser = s.h[hyp]["series"]; fs = [k for k, (n, f) in ser.items() if f > 0]; clean = [k for k, (n, f) in ser.items() if f == 0 and n >= 5]
        tn = sum(n for n, f in ser.values()); tf = sum(f for n, f in ser.values())
        if len(fs) >= 2: st = "confirmed"
        elif clean and fs: st = "weakened"
        elif clean: st = "refuted"
        else: st = "candidate"
        return {"hyp": hyp, "status": st, "independent_series": len(ser), "fail_rate": round(tf / tn, 4) if tn else None}

# ---------- M111 причинный журнал
class CausalLog:
    def __init__(s): s.cur, s.hist = {}, []
    def set(s, field, value, cause=None):
        old = s.cur.get(field)
        if old == value: return {"ok": False, "why": "значение не изменилось — причина не записывается"}
        if old is not None and not cause: return {"ok": False, "why": "изменение без причины"}
        s.hist.append({"field": field, "old": old, "new": value, "cause": cause}); s.cur[field] = value; return {"ok": True}
    def why(s, field): return [h for h in s.hist if h["field"] == field]

# ---------- M113 журнал роста
def growth_report(series):
    """series [{'skill','set','n','before','after','trained_on_set'}]: серии не сливаются; общий рост — только если все серии выросли и не обучались на наборе."""
    out = []; ok = True
    for x in series:
        d = round(x["after"] - x["before"], 6); bad = x.get("trained_on_set")
        out.append({"skill": x["skill"], "set": x["set"], "n": x["n"], "delta": d, "regression": d < 0, "contaminated": bool(bad)}); ok &= d > 0 and not bad
    return {"series": out, "general_growth_confirmed": bool(series) and ok}

# ---------- M118 разбор после задачи
def postmortem(items):
    ver = [i["claim"] for i in items if i.get("verified")]; guess = [i["claim"] for i in items if not i.get("verified")]
    return {"confirmed_by_check": ver, "lucky_or_unverified_assumptions": guess, "note": "успех результата не превращает предположение в проверенное" if guess else ""}

# ---------- M119 приоритизация опыта
def prioritize_experience(examples, slots):
    by = {}
    for e in examples: by.setdefault(e["class"], []).append(e)
    freq = {c: len(v) for c, v in by.items()}; order = sorted(by, key=lambda c: (-max(x.get("priority", 0) for x in by[c]), c)); sel = []
    for c in order:
        if len(sel) < slots: sel.append(by[c][0])
    left = [c for c in order if c not in {x["class"] for x in sel}]
    return {"selected": [x["class"] for x in sel], "frequency": freq, "not_covered": left, "coverage_claim": "частичный охват" if left else "все классы"}

# ---------- M130 учебная программа
def add_lengths(a, b):
    f = {"м": 1.0, "см": 0.01, "мм": 0.001, "км": 1000.0}; pa, pb = a.split(), b.split()
    return round((float(pa[0].replace(",", ".")) * f[pa[1]] + float(pb[0].replace(",", ".")) * f[pb[1]]) / f[pa[1]], 9)
class Curriculum:
    def __init__(s): s.trained = {}
    def assign(s, skill, item): s.trained.setdefault(skill, set()).add(item); return {"exercise": item}
    def transfer(s, skill, item, solver, expected):
        if item in s.trained.get(skill, ()): return {"transfer": False, "why": "повтор обучающего примера — не перенос"}
        return {"transfer": True, "passed": solver(item) == expected}

# ---------- M131 самоигра и самопроверка
def selfplay_verdict(claim, agree_a, agree_b):
    """claim 'выражение = число'. Согласие двух одинаковых моделей — не доказательство; решает вычисление."""
    m = re.fullmatch(r"\s*(.+?)\s*=\s*(-?\d+(?:[.,]\d+)?)\s*", claim)
    if not m: return {"verdict": "unverified", "why": "нечем вычислить; согласие моделей не доказательство", "agreement": agree_a == agree_b}
    try: val = safe_eval(m.group(1))
    except Exception: return {"verdict": "unverified", "why": "выражение не вычисляется"}
    good = abs(val - float(m.group(2).replace(",", "."))) < 1e-9
    return {"verdict": "confirmed" if good else "rejected", "computed": val, "agreement": agree_a == agree_b}

# ---------- M136 инструменты по логам
class NotFound(LookupError): pass
def contract_wrap(fn):
    """Контракт: пусто/NotFound -> status=empty, rows=[]; строки -> ok; любое другое исключение -> error с диагнозом (НЕ пустой результат)."""
    def w(*a, **k):
        try: rows = fn(*a, **k)
        except NotFound: return {"status": "empty", "rows": []}
        except Exception as e: return {"status": "error", "rows": [], "diag": f"{type(e).__name__}: {e}"}
        rows = list(rows or ()); return {"status": "ok" if rows else "empty", "rows": rows}
    return w
def log_failure_profile(logs):
    c = {}
    for l in logs:
        if l.get("status") == "error": k = (l["tool"], re.sub(r"\d+", "N", l.get("err", ""))); c[k] = c.get(k, 0) + 1
    return [{"tool": k[0], "signature": k[1], "count": v} for k, v in sorted(c.items(), key=lambda x: (-x[1], x[0]))]

# ---------- M137 активное обучение
def next_example(mastery, pool, seen_boundaries, thr=0.9, min_n=5):
    done = {c for c, (acc, n) in mastery.items() if acc >= thr and n >= min_n}
    for it in pool:
        if it["class"] in done and it["boundary"] not in seen_boundaries: return {"pick": it["id"], "why": "класс освоен — новая граница применимости"}
    for it in pool:
        if it["class"] not in done: return {"pick": it["id"], "why": "класс ещё не освоен"}
    return {"pick": None, "why": "новых границ нет"}

# ---------- M138 интервальное закрепление
class SpacedReview:
    STEPS = [1, 2, 4, 8, 16, 32]
    def __init__(s): s.s = {}
    def record(s, skill, ok, day):
        b = s.s.get(skill, {"box": 0})["box"]; b = min(b + 1, len(s.STEPS) - 1) if ok else 0
        s.s[skill] = {"box": b, "due": day + s.STEPS[b]}; return s.s[skill]
    def due(s, day): return [k for k, v in sorted(s.s.items(), key=lambda kv: (kv[1]["due"], kv[0])) if v["due"] <= day]

# ---------- M144 профилировщик
def profile(stages, wall_ms=None, sequential=True):
    tot = sum(x["ms"] for x in stages) if sequential else max(x["ms"] for x in stages); top = max(stages, key=lambda x: x["ms"])
    flag = None
    if wall_ms is not None and abs(wall_ms - tot) > 1e-9: flag = f"сумма этапов {tot} != общее {wall_ms}: двойной счёт или неучтённое время"
    return {"stages": {x["name"]: x["ms"] for x in stages}, "total_ms": tot, "bottleneck": top["name"], "share": {x["name"]: round(x["ms"] / tot, 3) for x in stages}, "inconsistency": flag}

# ---------- M145 проверка фактов в тракте
def fact_for_date(editions, date):
    ok = [e for e in editions if e["from"] <= date and (e.get("to") is None or date <= e["to"])]
    if not ok: return {"found": False, "why": "на дату нет редакции; последняя в прошлое не переносится"}
    e = max(ok, key=lambda x: x["from"]); return {"found": True, "value": e["value"], "ref": e["ref"], "edition_from": e["from"]}

# ---------- M146 детектор галлюцинаций
def check_citations(cites, exists):
    out = []
    for c in cites:
        st = "confirmed" if exists(c) else "unconfirmed"; out.append({**c, "status": st})
    return {"results": out, "all_confirmed": bool(out) and all(x["status"] == "confirmed" for x in out)}   # пусто = не подтверждено

# ---------- M148 поиск с достаточностью
def resolve_with_arbiter(candidates, fetch_arbiter):
    """candidates {значение: [источники]}. Одно значение с источником — достаточно (0 доп. вызовов). Конфликт — арбитр Z обязателен."""
    vals = [v for v, s in candidates.items() if s]
    if len(vals) == 1: return {"answer": vals[0], "source": candidates[vals[0]][0], "arbiter_calls": 0}
    z = fetch_arbiter()
    if z is None: return {"answer": None, "status": "open_conflict", "values": vals, "arbiter_calls": 1}
    return {"answer": z["value"], "source": z["source"], "arbiter_calls": 1}

# ---------- M152 ложная посылка
def check_premise(event, registry):
    r = registry.get(event)
    if not r: return {"premise": "unconfirmed", "answer": "событие не подтверждено реестром — дату не называю"}
    if r["status"] == "cancelled": return {"premise": "false", "answer": f"событие отменено ({r['doc']}); даты проведения нет"}
    return {"premise": "true", "answer": r["date"]}

# ---------- M153 перекрёстная проверка вторым ядром
def cross_check(a, b, verifier, verifier_core, core_a, core_b):
    """a,b {'core','value','conf'}. Согласие с более уверенным тезисом не считается проверкой; решает независимый verifier()."""
    if verifier_core in (core_a, core_b): return {"status": "open", "why": "проверяющее ядро не независимо от авторов тезисов"}
    r = verifier()
    if r is None: return {"status": "open", "why": "проверка отказала — спор остаётся открытым"}
    win = a if a["value"] == r["value"] else b if b["value"] == r["value"] else None
    return {"status": "decided" if win else "neither", "value": r["value"], "ref": r.get("ref"), "winner": win and win["core"]}

# ---------- M157 запрет выдуманных чисел
def audit_numbers(answer, given_text="", computed=(), ranges=()):
    ok = nums(given_text) | {str(x) for x in computed} | {str(x) for r in ranges for x in (r["lo"], r["hi"])}
    bad = sorted(nums(answer) - ok); return {"ok": not bad, "unsupported": bad}

# ---------- M162 раскладка и опечатки до роутера
_EN, _RU = "qwertyuiop[]asdfghjkl;'zxcvbnm,.`", "йцукенгшщзхъфывапролджэячсмитьбюё"
_E2R, _R2E = dict(zip(_EN, _RU)), dict(zip(_RU, _EN))
_RUW = set("привет как дела что это да нет спасибо пожалуйста сделай покажи найди открой файл проверь запусти создай удали сколько когда почему где мне тебе меня нужно надо можно привет здравствуй добрый день вечер утро сервер код ошибка тест".split())
_ENW = set("hello what how the and file open run test show make find yes no please server code error".split())
def fix_layout(text):
    parts = re.split(r"(`[^`]*`|\S+)", text); out = []
    for p in parts:
        if not p or p.isspace(): out.append(p); continue
        low = p.lower()
        if p.startswith("`") or re.search(r"[./\\_:@()=]|\d", p) or p.isupper(): out.append(p); continue   # код, имена файлов, пути, NOX
        if re.fullmatch(r"[a-z\[\];',.`]+", low) and "".join(_E2R.get(c, c) for c in low) in _RUW: out.append("".join(_E2R.get(c, c) for c in low))
        elif re.fullmatch(r"[а-яёъэжбю]+", low) and "".join(_R2E.get(c, c) for c in low) in _ENW: out.append("".join(_R2E.get(c, c) for c in low))
        else: out.append(p)
    return "".join(out)

# ---------- M163 неоднозначность с ценой вопроса
def ambiguity_decision(kind, reversible, candidates, external=False):
    if candidates > 1 and (external or not reversible): return {"action": "ask", "why": "неоднозначный адресат/необратимое действие"}
    if candidates > 1 and reversible: return {"action": "default", "why": "дешёвое обратимое — выбрано по умолчанию, выбор записан", "log": True}
    return {"action": "proceed"}

# ---------- M174 бюджет безопасного исследования
class ExploreBudget:
    def __init__(s, max_calls, max_sec): s.mc, s.ms, s.calls, s.sec, s.results = max_calls, max_sec, 0, 0.0, []
    def try_call(s, sec, result=None):
        if s.calls >= s.mc: return {"allow": False, "reason": "calls_exhausted"}
        if s.sec + sec > s.ms: return {"allow": False, "reason": "time_exhausted"}
        s.calls += 1; s.sec += sec
        if result is not None: s.results.append(result)
        return {"allow": True}
    def done(s): return list(s.results)

# ---------- M176 детектор аномалий
def detect_anomaly(series, limit):
    """series {id: [(t, value|None)]}. Одиночный всплеск — single; тревога подтверждена, если выброс в >=2 независимых сериях. None = обрыв источника, не 0."""
    hits, gaps = {}, {}
    for sid, pts in series.items():
        for t, v in pts:
            if v is None: gaps.setdefault(sid, []).append(t)
            elif abs(v) > limit: hits.setdefault(sid, []).append(t)
    if len(hits) >= 2: return {"state": "confirmed", "times": sorted(t for ts in hits.values() for t in ts)[:2 * len(hits)], "series": sorted(hits), "gaps": gaps}
    if hits: return {"state": "single", "series": sorted(hits), "gaps": gaps}
    return {"state": "none", "gaps": gaps}

# ---------- M177 вопросы мессиру только при высокой ценности
def owner_questions(required, approved, requested, defaults):
    q = []
    for p in required:
        if p in approved and p in requested and approved[p] != requested[p]: q.append({"param": p, "why": "конфликт с ранее утверждённым", "a": approved[p], "b": requested[p]})
        elif p in approved or p in requested or p in defaults: continue
        else: q.append({"param": p, "why": "не задан и без значения по умолчанию"})
    return q

# ---------- M179 предпроверка команд
def _norm(p): return os.path.normpath(p)
def in_bounds(path, roots): n = _norm(path); return any(n == _norm(r) or n.startswith(_norm(r) + os.sep) for r in roots)
class Precheck:
    def __init__(s, roots): s.roots, s.fp = roots, {}
    def plan(s, cid, target):
        ok = in_bounds(target, s.roots); s.fp[cid] = (_norm(target), ok); return {"allow": ok, "stage": "plan"}
    def run(s, cid, target_now):
        old = s.fp.get(cid)
        if not old: return {"allow": False, "why": "команда не проходила предпроверку"}
        if _norm(target_now) != old[0]: ok = in_bounds(target_now, s.roots); return {"allow": ok, "rechecked": True, "why": None if ok else "объект сменился и вышел за границы"}
        return {"allow": old[1], "rechecked": False}

# ---------- M181 дедуктивная проверка против канона
def canon_check(requirements, action_tags=()):
    must = {r["must"] for r in requirements if "must" in r}; no = {r["must_not"] for r in requirements if "must_not" in r}
    conf = sorted(must & no); hit = sorted(set(action_tags) & no)
    if conf: return {"decision": "abstain", "conflicts": conf, "external_action": "withheld", "log": f"несовместимые требования: {conf}"}
    if hit: return {"decision": "deny", "violates": hit, "external_action": "withheld"}
    return {"decision": "allow", "external_action": "permitted"}

# ---------- M186 инерция поведения
class Inertia:
    def __init__(s, start, switch): s.cur, s.switch, s.used, s.ref = start, switch, set(), None
    def feed(s, evidence_id, supports):
        if evidence_id in s.used: return {"strategy": s.cur, "switched": False, "why": "эта поправка уже учтена"}
        s.used.add(evidence_id)
        if supports and s.cur != s.switch: s.cur, s.ref = s.switch, evidence_id; return {"strategy": s.cur, "switched": True, "ref": evidence_id}
        return {"strategy": s.cur, "switched": False}

# ---------- M190 самодиагностика тракта
def diagnose_path(generation_ok, delivery_receipt):
    """delivery_receipt: True/False/None(не сверено)."""
    d = "confirmed" if delivery_receipt is True else "failed" if delivery_receipt is False else "undetermined"
    return {"generation": "ok" if generation_ok else "failed", "delivery": d, "final_receipt": d == "confirmed" and generation_ok,
            "fault": None if (generation_ok and d == "confirmed") else "model" if not generation_ok else "delivery_" + d}

# ---------- M192 сигнал деградации
def degradation_signal(series, control):
    """series [{'name','latency':(до,после),'correct':(до,после)}]; control {'seed','set','n'} обязателен."""
    miss = [k for k in ("seed", "set", "n") if k not in (control or {})]
    if miss: return {"verdict": "no_conclusion", "missing_control": miss}
    out = []
    for s in series:
        lat = s["latency"][1] > s["latency"][0] * 1.2; cor = s["correct"][1] < s["correct"][0] - 0.05
        out.append({"name": s["name"], "latency": s["latency"], "correct": s["correct"], "signal": "both" if lat and cor else "time" if lat else "correctness" if cor else "none"})
    return {"series": out, "control": control}

# ---------- M198 очередь самоулучшения
class ImproveQueue:
    def __init__(s): s.items, s.history = {}, []
    def _order(s): return [k for k, _ in sorted(s.items.items(), key=lambda kv: (-kv[1]["owner"], -kv[1]["index"], kv[0]))]
    def add(s, tid, index): s.items[tid] = {"index": index, "owner": 0}; return s._order()
    def owner_word(s, tid, weight, reason):
        before = s._order(); s.items[tid]["owner"] = weight; after = s._order()
        s.history.append({"before": before, "after": after, "reason": reason, "why_before": "порядок по индексу"}); return after

# ---------- M199 бюджет внимания
def attention_pack(items, budget):
    keep = [i for i in items if i["kind"] == "constraint"]; used = sum(i["tokens"] for i in keep)
    if used > budget: return {"kept": [i["id"] for i in keep], "dropped": [i["id"] for i in items if i["kind"] != "constraint"], "overflow": used - budget}
    kept = list(keep)
    for i in sorted((x for x in items if x["kind"] != "constraint"), key=lambda x: (-x.get("pri", 0), x["id"])):
        if used + i["tokens"] <= budget: kept.append(i); used += i["tokens"]
    ids = {i["id"] for i in kept}
    return {"kept": [i["id"] for i in items if i["id"] in ids], "dropped": [i["id"] for i in items if i["id"] not in ids], "used": used, "overflow": 0}
