# -*- coding: utf-8 -*-
"""S18/S55 юмор: три ворота перед шуткой + отозванные темы. state/humor.json. NOX НЕ генерирует шутку здесь — только решает,
уместна ли она (молчание — нормальный исход). Юмор RU и ES оценивается раздельно (lang в ключе повторов)."""
import os, json, time
ROOT = os.environ.get("NOX_ROOT", "/workspace/nox"); F = ROOT + "/state/humor.json"
def _load():
    try: return json.load(open(F, encoding="utf-8"))
    except Exception: return {"retracted": [], "told": []}
def _save(d):
    os.makedirs(os.path.dirname(F), exist_ok=True); t = F + ".tmp"
    json.dump(d, open(t, "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(t, F)
def retract(topic):
    """«хватит шутить про X»"""
    d = _load(); t = topic.strip().lower()
    if t not in d["retracted"]: d["retracted"].append(t)
    _save(d)
def may_joke(topic, lang, occasion_happened, playful_mood, joke_id):
    """Три ворота: 1) повод реально был (проверяемый факт общей истории), 2) собеседник в игривом настроении, 3) шутка не повторялась.
    Плюс: тема не отозвана. Возвращает (bool, причина)."""
    d = _load()
    if topic.strip().lower() in d["retracted"]: return False, "тема отозвана"
    if not occasion_happened: return False, "повод не подтверждён"
    if not playful_mood: return False, "настроение не игривое — молчание"
    if "%s:%s" % (lang, joke_id) in d["told"]: return False, "уже шутил (%s)" % lang
    return True, "ok"
def told(lang, joke_id):
    d = _load(); d["told"].append("%s:%s" % (lang, joke_id)); _save(d)
