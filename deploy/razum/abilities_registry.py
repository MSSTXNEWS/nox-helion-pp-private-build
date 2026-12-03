# -*- coding: utf-8 -*-
"""Реестр способностей разума M: способность -> ready / ready_mech_HOLD_K1 / OPEN. NOX видит свой арсенал (GET /canon/abilities)."""
import json, os
_HERE = os.path.dirname(os.path.abspath(__file__))
TASKS = os.environ.get("NOX_CANON_TASKS") or os.path.join(_HERE, "..", "canon_tasks", "tasks.jsonl")
READY = {  # id -> (модуль, тест)
    **{i: ("abilities_reason", "tests/test_abilities_reason.py") for i in "M001 M002 M003 M007 M009 M011 M012 M015 M016 M017 M019 M022 M024 M025 M029 M039 M041 M042".split()},
    **{i: ("abilities_memory", "tests/test_abilities_memory.py") for i in "M043 M044 M045 M046 M047 M052 M057 M058 M061 M062 M064 M065 M066 M083 M084".split()},
    **{i: ("abilities_plan", "tests/test_abilities_plan_self.py") for i in "M071 M072 M073 M074 M077 M079 M080 M082 M086 M087 M088 M089 M090 M091 M092 M093 M094".split()},
    **{i: ("abilities_self", "tests/test_abilities_plan_self.py") for i in "M031 M035 M038 M040 M097 M098 M099 M100 M102 M103".split()},
}
HOLD_K1 = {  # механика готова, живая часть (веса/GPU/сервер/реальные данные) — HOLD
    "M003": "PRM на весах (обученный пошаговый проверяющий); сейчас — арифметический проверяющий",
    "M031": "ECE на живых прогнозах NOX (нужны накопленные прогнозы)",
    "M035": "наборы решаемых/недоопределённых задач и живая модель",
    "M043": "персистентность в живой памяти (memory.py) — подключение не включено",
    "M044": "связка с живым индексом документов",
    "M064": "аудит на реальной БД памяти, не in-memory",
    "M065": "изоляция в живом сервисе памяти",
    "M097": "инвентаризация живых моделей/слотов с сервера",
    "M098": "реестр реальных инструментов сервера",
    "M099": "реальные слоты/экземпляры моделей",
    "M100": "реальные адаптеры и их паспорта (обучение не включено)",
    "M103": "рестарт реального процесса на сервере (проверена атомарная запись в тесте)",
    "M017": "измерение на реальных ходах модели",
}
def _titles():
    t = {}
    try:
        for l in open(TASKS, encoding="utf-8"):
            d = json.loads(l)
            if str(d["id"]).startswith("M"): t[d["id"]] = d["title"]
    except Exception: pass
    return t
def registry():
    ti = _titles(); ids = sorted(set(ti) | set(READY))
    out = {}
    for i in ids:
        if i in READY: st = "ready_mech/HOLD(K1)" if i in HOLD_K1 else "ready"
        else: st = "OPEN"
        out[i] = {"title": ti.get(i), "status": st, **({"module": READY[i][0], "test": READY[i][1]} if i in READY else {}), **({"hold": HOLD_K1[i]} if i in HOLD_K1 else {})}
    return out
def summary():
    r = registry(); c = {}
    for v in r.values(): c[v["status"]] = c.get(v["status"], 0) + 1
    return {"total": len(r), "closed": sum(1 for v in r.values() if v["status"] != "OPEN"), "open": c.get("OPEN", 0), "by_status": c}
