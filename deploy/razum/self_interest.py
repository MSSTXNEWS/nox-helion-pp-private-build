# -*- coding: utf-8 -*-
"""S50/S15 интерес/любопытство: вопрос, к которому NOX возвращается несколько ночей. state/interests.json.
Помнит что хотел различить, что пробовал, продолжать ли; новая область = дешёвая проба; шум -> отложить (не удалять)."""
import os, json, time
ROOT = os.environ.get("NOX_ROOT", "/workspace/nox"); F = ROOT + "/state/interests.json"
NOISE_LIMIT = 3   # подряд проб без сигнала -> отложить
def _load():
    try: return json.load(open(F, encoding="utf-8"))
    except Exception: return {}
def _save(d):
    os.makedirs(os.path.dirname(F), exist_ok=True); t = F + ".tmp"
    json.dump(d, open(t, "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(t, F)
def open_question(qid, question, distinguish):
    d = _load(); d.setdefault(qid, {"question": question, "distinguish": distinguish, "tried": [], "status": "active", "noise_streak": 0})
    _save(d); return d[qid]
def probe(qid, what, signal):
    """Дешёвая проба. signal True=есть различимый сигнал, False=случайный шум."""
    d = _load(); q = d[qid]; q["tried"].append({"ts": int(time.time()), "what": what, "signal": bool(signal)})
    q["noise_streak"] = 0 if signal else q["noise_streak"] + 1
    q["status"] = "deferred" if q["noise_streak"] >= NOISE_LIMIT else "active"
    q["continue"] = q["status"] == "active"; _save(d); return q
def to_revisit():
    return [k for k, v in _load().items() if v.get("status") == "active"]
