# -*- coding: utf-8 -*-
"""Эмоциональная оценка исхода (правила OCC, как в FAtiMA — переписаны на Python; C#-тулкит НЕ используется).
Вход: важность цели (0..1), априорная P(успех) (0..1), исход (True/False), опционально credit. Выход: состояние. Чистые функции."""
UNLIKELY, LIKELY, IMPORTANT = 0.35, 0.65, 0.6

def prospect(importance, p):
    """До исхода (OCC prospect-based): надежда/страх по вероятности и важности."""
    return {"hope": round(importance * p, 3), "fear": round(importance * (1 - p), 3)}

def appraise(importance, p, success, credit="self"):
    """После исхода. Возвращает {emotion, valence, intensity, secondary, unexpectedness, attributed}."""
    importance = min(1.0, max(0.0, float(importance))); p = min(1.0, max(0.0, float(p)))
    if success is None:
        return {"emotion": "neutral", "valence": 0.0, "intensity": 0.0, "secondary": [], "unexpectedness": 0.0, "attributed": credit}
    surprise = (1 - p) if success else p            # насколько исход был неожиданным
    sec = []
    if success:
        if p <= UNLIKELY:   emo = "relief"          # страх развеян, успех при низких шансах
        elif p >= LIKELY:   emo = "satisfaction"    # надежда подтверждена
        else:               emo = "joy"
        valence = 0.3 + 0.7 * importance
    else:
        if importance >= IMPORTANT: emo = "distress"
        elif p >= LIKELY:           emo = "disappointment"   # надежда не оправдалась
        else:                       emo = "mild_displeasure"
        if p >= LIKELY and emo == "distress": sec.append("disappointment")
        if p <= UNLIKELY: sec.append("fear_confirmed")
        valence = -(0.3 + 0.7 * importance)
    # атрибуция (OCC attribution): гордость/самокритика — только если авторство подтверждено
    if credit == "self": sec.append("pride" if success else "self_reproach")
    elif success and credit not in (None, "self"): sec.append("unearned_good_news")
    intensity = round(min(1.0, importance * (0.5 + 0.5 * surprise) + 0.1 * surprise), 3)
    return {"emotion": emo, "valence": round(valence, 3), "intensity": intensity, "secondary": sec,
            "unexpectedness": round(surprise, 3), "attributed": credit}
