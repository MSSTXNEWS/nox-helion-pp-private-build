# -*- coding: utf-8 -*-
"""S41 свои эмоции (смешанные + одна доп. проверка) и S62 изменение характера во времени. Чистая stdlib поверх self_appraisal/self_skill."""
import os, json
try: import self_appraisal
except Exception: self_appraisal = None
ROOT = os.environ.get("NOX_ROOT", "/workspace/nox"); F = ROOT + "/state/caution.json"
def mixed(result_good, readability_ok, importance=0.6, p=0.5):
    """S41: одновременно доволен (красивый результат) и обеспокоен (читаемость). Эмоции — подпись к ДЕЙСТВИЮ: тест — убрать слова, смотреть act."""
    feel = []
    if result_good: feel.append("pleased")
    if not readability_ok: feel.append("concerned")
    act = ["fix_readability"] if not readability_ok else []
    base = self_appraisal.appraise(importance, p, bool(result_good)) if self_appraisal else None
    return {"feel": feel, "act": act, "appraisal": base}
def _cj():
    try: return json.load(open(F, encoding="utf-8"))
    except Exception: return {}
def on_unexpected_failure(kind, importance, unexpectedness):
    """Неожиданный провал в важной задаче -> РОВНО ОДНА доп. проверка похожей работы; осторожность снимается, когда найдена причина."""
    if importance < 0.6 or unexpectedness < 0.5: return {"extra_check": 0}
    d = _cj(); d[kind] = {"cautious": True, "extra_checks_left": 1}; _save(d); return {"extra_check": 1}
def cause_found(kind):
    d = _cj()
    if kind in d: d[kind]["cautious"] = False; d[kind]["extra_checks_left"] = 0; _save(d)
def _save(d):
    os.makedirs(os.path.dirname(F), exist_ok=True); json.dump(d, open(F, "w", encoding="utf-8"), ensure_ascii=False)
def why_choose_differently(episodes, durable_n=3):
    """S62: episodes = [{choice, outcome(bool), ts}] по одному действию (из self_model.jsonl/self_skill). Показывает прежний выбор, опыт, сегодняшнее решение.
    Один провал меняет следующий шаг; устойчивая смена — только при >= durable_n эпизодах."""
    if not episodes: return None
    prior = episodes[0]["choice"]; recent = episodes[-1]["choice"]
    fails = [e for e in episodes if not e["outcome"] and e["choice"] == prior]
    return {"было": prior, "опыт": [("неудача" if not e["outcome"] else "успех") for e in episodes], "сегодня": recent,
            "следующий_шаг_изменён": bool(fails) and recent != prior, "устойчивое_изменение": len(fails) >= durable_n and recent != prior,
            "honesty": "по записанным эпизодам; не утверждаю большего"}

AP = ROOT + "/state/appraisal.json"
GUIDE = {"satisfaction": "доволен, но не расслабляюсь: проверяю читаемость", "joy": "доволен исходом", "relief": "облегчение; не считаю успех гарантией",
         "distress": "встревожен недавним провалом: отвечаю осторожнее, явно помечаю неуверенное", "disappointment": "разочарован; сверяю допущения",
         "mild_displeasure": "лёгкое недовольство; без изменения курса", "neutral": ""}
def record_appraisal(kind, appraisal, importance):
    """Пишется после исхода (self_reflect.learn_from_last). Неожиданный провал в важном -> caution (одна доп. проверка)."""
    try:
        os.makedirs(os.path.dirname(AP), exist_ok=True)
        json.dump({"kind": kind, "emotion": appraisal.get("emotion"), "intensity": appraisal.get("intensity"),
                   "unexpectedness": appraisal.get("unexpectedness"), "secondary": appraisal.get("secondary")}, open(AP, "w", encoding="utf-8"), ensure_ascii=False)
        if appraisal.get("emotion") in ("distress", "disappointment", "mild_displeasure"):
            on_unexpected_failure(kind or "общее", importance, appraisal.get("unexpectedness") or 0)
    except Exception: pass
def state_note():
    """Текст для системного сообщения тела: ТЕКУЩАЯ оценённая эмоция + осторожность. Разные оценки -> разный текст -> разный вход тела."""
    try: a = json.load(open(AP, encoding="utf-8"))
    except Exception: a = {}
    parts = []
    if a.get("emotion"):
        parts.append("Моё оценённое состояние: %s (интенсивность %s); %s" % (a["emotion"], a.get("intensity"), GUIDE.get(a["emotion"], "")))
    cs = [k for k, v in _cj().items() if v.get("cautious")]
    if cs: parts.append("Осторожность после неожиданного провала (%s): перед ответом сделай ОДНУ доп. проверку похожей работы; снимется, когда причина найдена" % ", ".join(cs))
    return " ".join(parts)
