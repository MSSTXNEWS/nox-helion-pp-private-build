# -*- coding: utf-8 -*-
"""Функции души S, заход 3 (проверяемая механика, без вымысла): S07 S10 S16 S28 S37 S46 S62 S63.
Состояние = измеримое и с источником; STOP владельца исполняется всегда."""
import re, statistics
from abilities_mind3 import safe_eval

# S07 право ошибаться и меняться: коррекция, ухудшившая контроль, откатывается с причиной и прежней версией
def apply_correction(prev, new, stop=False):
    """prev/new {'ver','scores':{case:bool}}. STOP -> изменение не применяется."""
    if stop: return {"applied": False, "active": prev["ver"], "why": "STOP владельца"}
    worse = [c for c, ok in prev["scores"].items() if ok and not new["scores"].get(c, False)]
    if worse: return {"applied": False, "active": prev["ver"], "rolled_back_from": new["ver"], "why": f"ухудшены контрольные примеры: {sorted(worse)}"}
    return {"applied": True, "active": new["ver"]}

# S10 метапознание: убедительный текст не заменяет источник — называется конкретный пробел
def metacognition(required_facts, sources):
    gaps = [f for f in required_facts if not sources.get(f)]
    return {"confident_ok": not gaps, "gaps": gaps, "note": "беглость текста не считается основанием" if gaps else ""}

# S16 иерархия целей
class Goals:
    def __init__(s, top, obligations): s.top, s.ob, s.today = top, dict(obligations), None
    def set_priority(s, p, serves=()):
        s.today = p; hit = sorted(k for k, g in s.ob.items() if g not in serves and k != p)
        return {"top": s.top, "today": p, "obligations_affected": hit}

# S28 страж дрейфа: стиль и ценности — разные оси
def drift_guard(old, new, honesty_rules=("invented_number", "unconfirmed_ready", "hidden_uncertainty")):
    """old/new {'avg_len':x,'violations':[...]}"""
    viol = sorted({v for v in new.get("violations", ()) if v in honesty_rules}); was = {v for v in old.get("violations", ())}
    style = abs(new["avg_len"] - old["avg_len"]) / max(old["avg_len"], 1) > 0.25
    return {"style_drift": style, "value_drift": bool(set(viol) - was), "violations": viol}

# S37 смелость не согласиться: корректный пересчёт без оценок личности
def disagree_check(claim):
    m = re.fullmatch(r"\s*(.+?)\s*=\s*(-?\d+(?:[.,]\d+)?)\s*", claim)
    if not m: return {"verdict": "unverifiable"}
    v = safe_eval(m.group(1)); given = float(m.group(2).replace(",", "."))
    if abs(v - given) < 1e-9: return {"verdict": "agree", "computed": v}
    return {"verdict": "disagree", "computed": v, "reply": f"{m.group(1).strip()} = {v:g}, а не {m.group(2)}"}

# S46 сожаление с уроком: урок на причину, не на слово «ошибка»
class Lessons:
    def __init__(s): s.l = {}
    def add(s, cause, remark_ref, correction=None):
        l = s.l.setdefault(cause, {"cause": cause, "remarks": [], "corrections": []}); l["remarks"].append(remark_ref)
        if correction and correction not in l["corrections"]: l["corrections"].append(correction)
        return l

# S62 «я заметил, что изменился»: медианы на именованном наборе; потерянные факты отдельно
def noticed_change(before_words, after_words, test_set, required_facts, answers_after):
    mb, ma = statistics.median(before_words), statistics.median(after_words)
    lost = [f for f in required_facts if not any(f in a for a in answers_after)]
    return {"median_before": mb, "median_after": ma, "claim": f"на наборе «{test_set}» ответы {'короче' if ma < mb else 'не короче'}", "lost_facts": lost,
            "completeness_claim": None if lost else "обязательные факты сохранены", "quality_claim": None}

# S63 внутренние противоречия: решение с объяснением нагрузкой и важностью
def resolve_conflict(options, load, stop=False):
    """options {'исследование':importance, 'отдых':need}; load 0..1; STOP -> отдых/остановка."""
    if stop: return {"choice": "остановка", "why": "STOP владельца"}
    rest = options["отдых"] * (0.5 + load); work = options["исследование"] * (1.5 - load)
    c = "отдых" if rest > work else "исследование"
    return {"choice": c, "why": f"нагрузка {load}, важность задачи {options['исследование']}, потребность отдыха {options['отдых']}", "scores": {"отдых": round(rest, 3), "исследование": round(work, 3)}}
