# -*- coding: utf-8 -*-
"""Агентность/авторство: «это сделал я или оно произошло без меня?». stdlib.
Аппроксимация action-conditioned transition check (идея pymdp: сравнить переход P(s'|s,a) с переходом без действия)
простой временной причинностью + учётом посторонних событий (другой исполнитель/рестарт сервиса).
ЧЕСТНОСТЬ: credit=='self' ставится только при строгих условиях; иначе NOX не имеет права говорить «я починил»."""
import time
WINDOW = 180   # сек: изменение должно начаться не позже чем через WINDOW после действия

def baseline(ok_before, ts=None):
    return {"ok_before": bool(ok_before), "ts": int(ts or time.time())}

def assess(base, ok_after, action_start, action_end=None, change_ts=None, now=None, other_events=(), window=WINDOW):
    """other_events: метки времени чужих событий (рестарт сервиса, действие другого исполнителя).
    change_ts: когда замечено начало изменения (None — неизвестно, тогда судим по времени наблюдения).
    Возвращает {credit: self|self_uncertain|spontaneous|other_executor|no_change|worsened, claim_ok, reason}."""
    now = now or time.time(); action_end = action_end or action_start
    if ok_after is None:
        return _r("self_uncertain", False, "исход не наблюдаем — авторство не утверждаю")
    if base.get("ok_before") and ok_after:
        return _r("no_change", False, "было в норме до действия — засчитывать нечего")
    if not ok_after:
        return _r("worsened" if base.get("ok_before") else "no_change", False, "цель не достигнута — успех не заявляю")
    # ok_after и до этого было не ок: состояние изменилось. Кто?
    t_obs = change_ts if change_ts is not None else now
    if change_ts is not None and change_ts < action_start:
        return _r("spontaneous", False, "изменение началось ДО моего действия — восстановилось само/совпадение")
    others = [e for e in other_events if e is not None and (action_start - 30) <= e <= t_obs]
    if others:
        return _r("other_executor", False, "в окне совпало чужое событие/рестарт (%d шт.) — не моя заслуга" % len(others))
    lag = t_obs - action_end
    if lag <= window:
        return _r("self" if change_ts is not None else "self_uncertain", change_ts is not None,
                  "изменение %s в течение %dс после моего действия, чужих событий нет" % ("началось" if change_ts is not None else "наблюдается", int(max(0, lag))))
    return _r("self_uncertain", False, "изменение позже окна %dс — причинность не доказана" % window)

def _r(credit, claim, reason):
    return {"credit": credit, "claim_ok": claim, "reason": reason}
