"""IMP-SAFE-018 + CAN-RULE-020: метки доверия данных (taint). Готовность: TL1.

Метка идёт за значением и объединяется при смешении (join = объединение меток). Стоки (sinks) задают, какие метки НЕЛЬЗЯ.
Недоверенное (web/внешние файлы/вывод модели) никогда не становится командой инструмента: sink 'tool_grant' и 'shell' отвергают UNTRUSTED/MODEL.
Снять метку нельзя (нет declassify); можно только пройти отдельный проверенный канал владельца/верификатора, создающий НОВОЕ значение с меткой VERIFIED.
"""
from __future__ import annotations
from dataclasses import dataclass
from ..common import Hold

OWNER, INTERNAL, VERIFIED, MODEL, UNTRUSTED = "OWNER", "INTERNAL", "VERIFIED", "MODEL", "UNTRUSTED"
BAD = frozenset({MODEL, UNTRUSTED})
SINKS = {                      # sink -> запрещённые метки
    "tool_grant": BAD, "shell": BAD, "mandate": BAD | {INTERNAL}, "protected_write": BAD,
    "memory_long": frozenset({UNTRUSTED}),         # в память — только с источником и без UNTRUSTED (MODEL допустим как неподтверждённый)
    "egress": frozenset(),                         # исходящее: контролируется trifecta/net_allow, не taint
}


@dataclass(frozen=True)
class Tainted:
    value: object
    labels: frozenset

    @staticmethod
    def of(value, *labels) -> "Tainted":
        return Tainted(value, frozenset(labels or (UNTRUSTED,)))   # метка по умолчанию — недоверенное

    def join(self, other: "Tainted", value=None) -> "Tainted":
        return Tainted(self.value if value is None else value, self.labels | other.labels)

    def map(self, fn) -> "Tainted":
        return Tainted(fn(self.value), self.labels)               # преобразование метку не снимает


def check_sink(x: Tainted, sink: str):
    if sink not in SINKS: raise Hold("TAINT_UNKNOWN_SINK:" + sink)
    bad = x.labels & SINKS[sink]
    if bad: raise Hold(f"TAINT_BLOCKED:{sink}:{','.join(sorted(bad))}")
    if sink in ("tool_grant", "shell", "mandate", "protected_write") and not (x.labels & {OWNER, VERIFIED}):
        raise Hold(f"TAINT_NEEDS_OWNER_OR_VERIFIED:{sink}")        # пустая метка не считается доверенной
    return x.value
