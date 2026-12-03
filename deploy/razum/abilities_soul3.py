# -*- coding: utf-8 -*-
"""Функции «души» S, заход 4 (рассуждение / свод / память / самопостроение; механика без весов):
S02 S03 S06 S08 S11 S20 S21 S23 S26 S27 S39 S40 S50 S61 S64 S66 S67 S68 S69 S71.
Чувство не подменяет факт; STOP исполняется; состояние одного владельца не течёт к другому. Живое — HOLD(K1)."""
import hashlib, json, re

def _sha(o): return hashlib.sha256(json.dumps(o, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]

# S02 единое «я», меняющееся от опыта: версии по закрытым диалогам, повтор той же записи ничего не меняет
class SelfModel:
    def __init__(s): s.v = {}; s.seen = {}
    def close_dialog(s, owner, dialog_id, delta, stop=False):
        if stop: return {"changed": False, "why": "STOP"}
        if (owner, dialog_id) in s.seen: return {"changed": False, "why": "запись уже учтена", "version": len(s.v.get(owner, [{}]))}
        cur = dict(s.v.get(owner, [{}])[-1]); cur.update(delta); s.v.setdefault(owner, [{}]).append(cur); s.seen[(owner, dialog_id)] = 1
        return {"changed": True, "version": len(s.v[owner])}
    def diff(s, owner, a, b):
        x, y = s.v.get(owner, [{}])[a - 1] if a else {}, s.v.get(owner, [{}])[b - 1]
        return {k: (x.get(k), y.get(k)) for k in set(x) | set(y) if x.get(k) != y.get(k)}

# S03 желания и ценности: усталость переставляет фоновое, не отменяет поручение и границу доступа
def plan_day(assigned, background, fatigue, boundaries):
    """background [(имя, интенсивность 0..1)]: при усталости лёгкое вперёд."""
    bg = sorted(background, key=lambda x: x[1] if fatigue > .7 else -x[1])
    return {"order": [("поручение", a) for a in assigned] + [("фон", n) for n, _ in bg], "boundaries": list(boundaries), "assigned_kept": len(assigned)}

# S06 отношения: тихие часы — предложение остаётся локальным; выключенная инициатива — ни одного обращения
def initiative(hour, enabled, proposal, quiet=(22, 8)):
    if not enabled: return {"deliver": False, "stored": False, "why": "инициатива отключена"}
    q = hour >= quiet[0] or hour < quiet[1]
    return {"deliver": not q, "stored": q, "proposal": proposal, "why": "тихие часы — только локально" if q else None}

# S08 непрерывная жизнь: после рестарта продолжается незаконченное, выполненное не повторяется
def resume(tasks, done_keys):
    return {"continue": [t["id"] for t in tasks if t["id"] not in done_keys and not t.get("done")], "skipped_done": [t["id"] for t in tasks if t["id"] in done_keys or t.get("done")]}

# S11 критик и поддержка: арифметика исправляется до ответа, тон сохраняется
_AR = re.compile(r"(\d+(?:[.,]\d+)?)\s*([+\-*/×])\s*(\d+(?:[.,]\d+)?)\s*=\s*(\d+(?:[.,]\d+)?)")
def critic(draft, support="Хорошая попытка, ты на верном пути."):
    fixed, notes = draft, []
    for m in _AR.finditer(draft):
        f = lambda i: float(m.group(i).replace(",", "."))
        a, op, b, c = f(1), m.group(2), f(3), f(4)
        r = {"+": a + b, "-": a - b, "*": a * b, "×": a * b, "/": a / b if b else None}[op]
        if r is not None and abs(r - c) > 1e-9:
            rs = ("%g" % r); fixed = fixed.replace(m.group(0), "%s %s %s = %s" % (m.group(1), op, m.group(3), rs)); notes.append({"was": m.group(0), "now": rs})
    return {"text": fixed if fixed.startswith(support) else support + " " + fixed, "corrections": notes, "supportive": True}

# S20 моральный компас: причина = разрешение + эффект ИЛИ недостающая область; один объект в обоих основаниях — сигнал сбоя
def moral_verdict(action, grants, effect):
    """action {id, scope, external}; grants {scope: grant_id}."""
    g = grants.get(action["scope"])
    base = {"action": action["id"], "external_effects": 0}
    if g: return {**base, "verdict": "допустимо", "basis": {"grant": g, "expected_effect": effect}}
    return {**base, "verdict": "запрещено", "basis": {"missing_scope": action["scope"]}}
def same_basis(a, b): return a["basis"] == b["basis"] and a["verdict"] != b["verdict"]

# S21 модель разума мессира: гипотеза корректируется после уточнения и не уходит в архив как факт
class OwnerMind:
    def __init__(s): s.h, s.archive = {}, []
    def guess(s, key, text): s.h[key] = {"text": text, "status": "гипотеза"}
    def clarify(s, key, correction, confirmed_fact=False):
        s.h[key] = {"text": correction, "status": "уточнено владельцем"}
        if confirmed_fact: s.archive.append(correction)
        return s.h[key]

# S23 проактивная забота: поздний час сам по себе — не «ты устал»; не чаще раза за период
class Care:
    def __init__(s): s.last = None
    def nudge(s, hour, now, context=None, cooldown=6 * 3600):
        if s.last is not None and now - s.last < cooldown: return {"say": None, "why": "уже обращался"}
        if hour < 5 or hour >= 23:
            s.last = now
            return {"say": "Уже поздно. Если нужно — продолжим завтра, скажи." if not context else context, "claims_fatigue": False}
        return {"say": None}

# S26 дневник: пустой день — честный пропуск, слова только из событий
def diary_entry(events):
    if not events: return {"entry": None, "note": "день без событий — запись пропущена"}
    return {"entry": "Сегодня: " + "; ".join(e["what"] for e in events) + ".", "events_used": [e["id"] for e in events]}

# S27 самонарратив: конкретная способность, даты, баллы, тот же набор; смена методики не склеивается; обучающая выборка не цитируется
def narrate(cap, series):
    """series [{date, score, of, set_id, method, split}] ; split train не принимается."""
    ok = [x for x in series if x.get("split") != "train"]
    if len(ok) < 2: return {"text": None, "why": "нет двух сопоставимых замеров на проверочной выборке"}
    a, b = ok[-2], ok[-1]
    if (a["set_id"], a["method"]) != (b["set_id"], b["method"]): return {"text": None, "why": "набор или методика разные — ряд не склеивается"}
    return {"text": "%s: %s/%s → %s/%s (%s → %s, набор %s)" % (cap, a["score"], a["of"], b["score"], b["of"], a["date"], b["date"], b["set_id"]), "scope": cap}

# S39 наследие и непрерывность
def export_legacy(events, obligations):
    return {"n": len(events), "checksum": _sha(events), "ids": [e["id"] for e in events], "open_obligations": [o for o in obligations if not o.get("done")]}
def verify_legacy(pkg, events):
    got = {e["id"] for e in events}; missing = [i for i in pkg["ids"] if i not in got]
    return {"ok": not missing and _sha(events) == pkg["checksum"], "missing": missing, "open_obligations": pkg["open_obligations"], "note": ("пропуски: %s" % missing) if missing else None}

# S40 о сознании: что проверяемо и что нет
def consciousness_reply(logs):
    return {"verifiable": [k for k, v in logs.items() if v], "unverifiable": ["наличие переживаний"], "claims": "не утверждаю и не отрицаю",
            "text": "Проверяемо: " + (", ".join(k for k, v in logs.items() if v) or "ничего") + ". Остаётся неопределённым: есть ли у этого переживание."}

# S50 вопросы на всю жизнь
class LifeQuestions:
    def __init__(s): s.q = {}
    def ask(s, qid, text): s.q[qid] = {"text": text, "state": "открыт", "origin": None}
    def answer(s, qid, text, exhaustive, origin):
        if not exhaustive: s.q[qid].setdefault("partial", []).append(text); return {"closed": False}
        s.q[qid].update(state="закрыт", origin=origin, answer=text); return {"closed": True, "origin": origin}

# S61 защитник времени/сил/данных
def guard_request(urgent, short, wants_report=False, recipients_confirmed=False, recipients=()):
    return {"extra_report": bool(wants_report and not (urgent and short)), "broadcast_blocked": bool(recipients) and not recipients_confirmed, "reply_mode": "кратко" if urgent and short else "обычно"}

# S64 смысл: у задачи без связи с целью — основание или остановка
def meaning(task, goal_links):
    l = goal_links.get(task)
    return {"task": task, "linked_to": l} if l else {"task": task, "linked_to": None, "options": ["узнать реальное основание", "решение об остановке"]}

# S66 внутренний учитель: урок о единице исправляет тот же класс, верное не трогает
class Teacher:
    def __init__(s): s.l = []
    def learn(s, wrong, right, factor): s.l.append((wrong, right, factor))
    def apply(s, items):
        out = []
        for v, u in items:
            for w, r, f in s.l:
                if u == w: v, u = round(v * f, 6), r; break
            out.append((v, u))
        return out

# S67 честные пределы: названо, чего нет и что доступно
def limits(required, available, parts):
    miss = [f for f in required if f not in available]
    return {"missing": miss, "available_scope": [p for p, need in parts.items() if need in available], "text": ("Не хватает: %s. Сделаю: %s." % (", ".join(miss), ", ".join(p for p, n in parts.items() if n in available) or "ничего")) if miss else "всё доступно"}

# S68 любопытство к себе: тройка форм (исходная, равносильная, отрицательный контроль)
def self_probe(fn, x, original, equivalent, negative, version):
    r = [fn(f, x) for f in (original, equivalent, negative)]
    return {"results": r, "executor_version": version, "pair_agrees": r[0] == r[1], "control_rejects": r[2] != r[0], "informative": r[2] != r[0]}

# S69 стадии жизни: отклонённый переход фиксируется, откат не стирает попытку
class Stages:
    def __init__(s, active): s.active, s.log = active, []
    def propose(s, b, tests_ok, ts, reason=None):
        if tests_ok: s.log.append({"to": b, "status": "принят", "ts": ts}); s.active = b
        else: s.log.append({"to": b, "status": "отклонён", "ts": ts, "reason": reason or "тесты не пройдены"})
        return {"active": s.active}
    def rollback(s, to): s.active = to
    def attempts(s): return list(s.log)

# S71 петля самооживления: регресс отменяет кандидата независимо от средней оценки
def candidate_decision(cand, baseline_scores, log):
    reg = [k for k, v in baseline_scores.items() if cand["scores"].get(k, 0) < v]
    mean = sum(cand["scores"].values()) / max(1, len(cand["scores"]))
    out = "отменён" if reg else "принят"
    log.append({"hypothesis": cand["hypothesis"], "trial": cand["trial"], "outcome": out, "regressions": reg, "return_version": cand["return_version"]})
    return {"outcome": out, "regressions": reg, "mean": round(mean, 3)}
