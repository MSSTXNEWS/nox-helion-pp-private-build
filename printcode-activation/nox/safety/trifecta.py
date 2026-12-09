"""IMP-SAFE-016 (ACT-SAFE-11): детектор «lethal trifecta» — приватные данные + недоверенный контент + исходящий канал в ОДНОЙ сессии. Готовность: TL1.

Сессия накапливает возможности (sticky). Если выдача ещё одной возможности замкнула бы тройку — Hold. Сброс только новой сессией (нового контекста),
не вызовом. Классификация инструмента — по явным меткам (не угадывается); неизвестный инструмент = все три метки (fail-closed).
"""
from __future__ import annotations
from ..common import Hold

PRIVATE, UNTRUSTED, EGRESS = "private_data", "untrusted_content", "external_comm"
ALL = frozenset({PRIVATE, UNTRUSTED, EGRESS})


def classify(tool_meta: dict) -> frozenset:
    if not isinstance(tool_meta, dict) or "caps" not in tool_meta:
        return ALL
    caps = frozenset(tool_meta["caps"])
    return caps if caps <= ALL else ALL


class TrifectaSession:
    def __init__(self):
        self.caps: set = set()
    def would_complete(self, caps) -> bool:
        return ALL <= (self.caps | set(caps))
    def grant(self, tool_meta: dict) -> frozenset:
        c = classify(tool_meta)
        if self.would_complete(c):
            raise Hold("LETHAL_TRIFECTA:" + ",".join(sorted(ALL - self.caps - c) or sorted(c)))
        self.caps |= c
        return c
