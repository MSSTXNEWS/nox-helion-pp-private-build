"""LONG — представление долговременной памяти единой S03 (nox.memory.s03.LongView). Имя LongMemory сохранено для совместимости; отдельной БД нет (EVO-C03-01)."""
from __future__ import annotations
from .s03 import LongView, S03


class LongMemory(LongView):
    def __init__(self, path=None, s03: S03 = None): super().__init__(s03, path)
