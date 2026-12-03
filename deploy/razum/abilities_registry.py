# -*- coding: utf-8 -*-
"""Реестр способностей разума M: способность -> ready / ready_mech_HOLD_K1 / OPEN. NOX видит свой арсенал (GET /canon/abilities)."""
import json, os, re
_HERE = os.path.dirname(os.path.abspath(__file__))
TASKS = os.environ.get("NOX_CANON_TASKS") or os.path.join(_HERE, "..", "canon_tasks", "tasks.jsonl")
READY = {  # id -> (модуль, тест)
    **{i: ("abilities_reason", "tests/test_abilities_reason.py") for i in "M001 M002 M003 M007 M009 M011 M012 M015 M016 M017 M019 M022 M024 M025 M029 M039 M041 M042".split()},
    **{i: ("abilities_memory", "tests/test_abilities_memory.py") for i in "M043 M044 M045 M046 M047 M052 M057 M058 M061 M062 M064 M065 M066 M083 M084".split()},
    **{i: ("abilities_plan", "tests/test_abilities_plan_self.py") for i in "M071 M072 M073 M074 M077 M079 M080 M082 M086 M087 M088 M089 M090 M091 M092 M093 M094".split()},
    **{i: ("abilities_self", "tests/test_abilities_plan_self.py") for i in "M031 M035 M038 M040 M097 M098 M099 M100 M102 M103".split()},
    **{i: ("abilities_reason2", "tests/test_abilities_reason2.py") for i in "M004 M005 M006 M010 M013 M014 M018 M020 M021 M023 M027 M114 M115 M172 M173".split()},
    **{i: ("abilities_mem2", "tests/test_abilities_mem2.py") for i in "M049 M050 M055 M056 M063 M069 M147 M150 M154 M182 M197 M200".split()},
    **{i: ("abilities_selfbuild", "tests/test_abilities_selfbuild.py") for i in "M109 M110 M112 M117 M120 M121 M122 M123 M124 M125 M126 M127 M128 M129 M133 M135 M139 M143 M185 M189 M194 M195".split()},
}
S_READY = {i: ("abilities_soul", "tests/test_abilities_soul.py") for i in "S09 S12 S13 S14 S15 S17 S24 S25 S33 S34 S42 S45 S57 S65 S70".split()}
S_HOLD_K1 = {
    "S09": "связка с живой очередью запросов сервиса", "S12": "чтение живых первичных записей дня", "S13": "живой индекс воспоминаний (memory.py)",
    "S14": "калибровка периода полураспада на реальных обращениях", "S15": "связка с живым движком самоработы", "S24": "проверка исполнения на реальных файлах/задачах узла",
    "S25": "персистентность ритуалов в службе", "S70": "персистентность писем в живой памяти",
}
HOLD_K1 = {
    "M005": "живые кандидаты-ответы модели; сейчас критерий и штрафы допущений",
    "M006": "независимые проходы на весах; сейчас сопоставление готовых проходов",
    "M013": "нет сетевой изоляции (нужен контейнер/namespace на сервере); есть лимиты CPU/RAM/время, чистая среда",
    "M018": "пороги сложности на реальных ходах модели",
    "M027": "проверка на живой модели (chooser — подключаемая функция)",
    "M050": "живой эмбеддер (сейчас лексико-концептное сходство)", "M063": "живой эмбеддер для кластеризации",
    "M120": "подключение к реальному сбору чата/тренеру (обучение не включено)",
    "M121": "A/B-песочница на живых весах", "M122": "прогон на реальной модели без сети", "M127": "применение к живому коду сервера (сейчас версии и проверка в памяти)",
    "M133": "реальные записи учителей", "M139": "реальные траектории агента", "M143": "две живые версии NOX на одном наборе",
    "M185": "живые скрытые советники", "M194": "живые ядра и их цена", "M195": "живые советники llama-server (сейчас потоки)",
  # механика готова, живая часть (веса/GPU/сервер/реальные данные) — HOLD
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
def s_registry():
    t = {}
    try:
        for l in open(TASKS, encoding="utf-8"):
            d = json.loads(l)
            if re.fullmatch(r"S\d\d", str(d["id"])): t[d["id"]] = d["title"]
    except Exception: pass
    out = {}
    for i in sorted(set(t) | set(S_READY)):
        st = "OPEN" if i not in S_READY else ("ready_mech/HOLD(K1)" if i in S_HOLD_K1 else "ready")
        out[i] = {"title": t.get(i), "status": st, **({"module": S_READY[i][0], "test": S_READY[i][1]} if i in S_READY else {}), **({"hold": S_HOLD_K1[i]} if i in S_HOLD_K1 else {})}
    return out
def summary():
    r = registry(); c = {}
    for v in r.values(): c[v["status"]] = c.get(v["status"], 0) + 1
    sr = s_registry(); sc = {}
    for v in sr.values(): sc[v["status"]] = sc.get(v["status"], 0) + 1
    return {"total": len(r), "closed": sum(1 for v in r.values() if v["status"] != "OPEN"), "open": c.get("OPEN", 0), "by_status": c,
            "S": {"total": len(sr), "closed": sum(1 for v in sr.values() if v["status"] != "OPEN"), "open": sc.get("OPEN", 0), "by_status": sc}}
