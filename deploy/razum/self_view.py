# -*- coding: utf-8 -*-
"""S37/S54 собственный взгляд/вкус: позиция, область, сильная альтернатива, что изменит мнение, кем выбрано. state/views.json.
Владелец заказал стиль -> chosen_by=owner (вкус НЕ подменяет заказ); «реши сам» -> chosen_by=self + история."""
import os, json, time
ROOT = os.environ.get("NOX_ROOT", "/workspace/nox"); F = ROOT + "/state/views.json"
def _load():
    try: return json.load(open(F, encoding="utf-8"))
    except Exception: return {}
def _save(d):
    os.makedirs(os.path.dirname(F), exist_ok=True); t = F + ".tmp"
    json.dump(d, open(t, "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(t, F)
def hold(topic, position, scope, alternative, mind_changer, chosen_by="self"):
    """chosen_by: 'owner' (заказал конкретный стиль) | 'self' (владелец сказал «реши сам»). Прежняя позиция уходит в history."""
    d = _load(); v = d.get(topic, {"history": []})
    if v.get("position") and v["position"] != position:
        v["history"].append({k: v.get(k) for k in ("position", "scope", "alternative", "mind_changer", "chosen_by", "ts")})
    v.update(position=position, scope=scope, alternative=alternative, mind_changer=mind_changer, chosen_by=chosen_by, ts=int(time.time()))
    d[topic] = v; _save(d); return v
def revise(topic, observation_matches_mind_changer, new_position=None):
    """Позицию меняет только наблюдение, названное в mind_changer (а не нажим)."""
    d = _load(); v = d.get(topic)
    if not v or not observation_matches_mind_changer or not new_position: return v
    return hold(topic, new_position, v["scope"], v["position"], v["mind_changer"], v["chosen_by"])
def get(topic): return _load().get(topic)
