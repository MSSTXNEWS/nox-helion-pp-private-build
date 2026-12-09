"""Классификатор СЛОЖНОСТИ задачи в Шаге 0 (решение владельца: адаптивный консилиум). Готовность: TL1. ДЕТЕРМИНИРОВАННО (одинаковый вход -> одинаковый результат), без модели, ~0 мс, объяснимо (signals).
Уровни -> число советников: simple=2 (r1,r2: рассуждение/углубление), medium=3 (+srch: поиск свежего), hard=4 (+r4: доп. рассуждение/доменный). Критик, V (на слоте критика) и сборщик — всегда.
Сигналы (каждый — вес; порог: score<3 simple, 3..5 medium, >=6 hard; потолок задаёт ПУЛ советников, назначенный владельцем):
  длина запроса, число подвопросов (? и перечисления), число ссылок на ID паспорта/канона, критерии приёмки, «свежесть» (нужна сеть: сегодня/новости/курс/последн/актуал/версия/2026), ширина (сравни/архитектур/спроектируй/докажи/аудит/стратегия),
  предметная сложность (код/SQL/математика/право/медицина/безопасность), риск (необратимое/деньги/ключи/деплой) — повышает на 1 ступень, но не выше пула.
Результат пишется в Шаг 0 (cascade.complexity), в провенанс ответа и в «как думал» (число советников видно). Нельзя занизить уровень вручную ниже вычисленного без явного override владельца (override фиксируется)."""
from __future__ import annotations
import re
from ..common import Hold

LEVEL_ADVISORS = {"simple": 2, "medium": 3, "hard": 4}
_FRESH = re.compile(r"сегодня|сейчас|новост|курс|послед|актуал|свеж|верси[яи]|202[5-9]|цен[аы]|погод|today|latest|news|price|current", re.I)
_BROAD = re.compile(r"сравн|архитектур|спроектир|докаж|аудит|стратег|планир|обоснуй|оптимизир|рефактор|мигрир|compare|design|prove|audit|strategy|trade-?off", re.I)
_DOMAIN = re.compile(r"код|функци|sql|алгоритм|математ|интеграл|уравнен|юридич|договор|закон|иск\b|медицин|диагноз|безопасн|уязвим|шифр|compile|regex|python|rust|docker|kubernetes", re.I)
_RISK = re.compile(r"необратим|удал[иьяю]|деньг|платёж|платеж|ключ|секрет|деплой|выкат|прод\b|production|drop\s+table|rm\s+-rf", re.I)
_ID = re.compile(r"\b[A-Z]{2,6}-[A-Z0-9]+-\d{1,4}\b|\b(?:CAN|IMP|MECH|ACT|ROLE|NX\d*)[-A-Z0-9]*-\d{1,4}\b")
_LIST = re.compile(r"(?m)^\s*(?:[-*]|\d+[.)])\s+\S")


def classify(text: str, acceptance=None, pool_size: int = 4, override: str = None) -> dict:
    t = str(text or ""); sig = []; score = 0
    def add(name, w):
        nonlocal score
        if w: sig.append(f"{name}:+{w}"); score += w
    n = len(t); add("len", 0 if n < 120 else 1 if n < 400 else 2 if n < 1200 else 3)
    qs = t.count("?") + len(_LIST.findall(t)); add("subq", 0 if qs <= 1 else 1 if qs <= 3 else 2)
    ids = len(set(_ID.findall(t))); add("ids", 0 if ids == 0 else 1 if ids <= 2 else 2)
    acc = [a for a in (acceptance if isinstance(acceptance, list) else [acceptance]) if str(a or "").strip()]; add("criteria", 0 if len(acc) <= 1 else 1 if len(acc) <= 3 else 2)
    fresh = bool(_FRESH.search(t)); add("fresh", 2 if fresh else 0)
    add("broad", 2 if _BROAD.search(t) else 0); add("domain", 1 if _DOMAIN.search(t) else 0)
    level = "simple" if score < 3 else "medium" if score < 6 else "hard"
    if fresh and level == "simple": level = "medium"                              # нужна сеть -> советник поиска
    risk = bool(_RISK.search(t))
    if risk and level != "hard": level = "medium" if level == "simple" else "hard"; sig.append("risk:+1step")
    computed = level; ov = None
    if override is not None:
        if override not in LEVEL_ADVISORS: raise Hold("COMPLEXITY_BAD_OVERRIDE")
        ov = override; level = override                                           # override владельца — фиксируется в результате
    want = LEVEL_ADVISORS[level]; got = min(want, max(2, int(pool_size))); capped = got < want
    if capped: level = {2: "simple", 3: "medium", 4: "hard"}[got]
    return {"level": level, "advisors": got, "computed": computed, "score": score, "signals": sig, "needs_search": fresh or level != "simple", "capped_by_pool": capped, "override": ov, "risk": risk}
