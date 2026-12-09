"""WORKING — представление рабочей памяти единой S03 (nox.memory.s03.WorkingView). Консолидация в LONG — только по приёмке COMBANK (EVO-C03-10)."""
from __future__ import annotations
from .s03 import WorkingView, S03


class WorkingMemory(WorkingView):
    def __init__(self, max_items: int = 256, max_chars: int = 200_000, ttl: float = 3600, s03: S03 = None, session: str = None):
        super().__init__(s03, max_items, max_chars, ttl, session)
