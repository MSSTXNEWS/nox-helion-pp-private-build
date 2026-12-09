"""ACT-MEM WORKING: рабочая память (контекст оборота). Готовность: TL2.

Ограничена по числу записей и «токенам» (оценка по символам); вытеснение — по давности с учётом pin.
Консолидация (сон): consolidate(long) переносит в LONG ТОЛЬКО записи с источником и verified=True.
"""
from __future__ import annotations
import time
from collections import OrderedDict
from ..common import Hold
from ..safety import secrets_guard
from .long import LongMemory

class WorkingMemory:
    def __init__(self, max_items: int = 256, max_chars: int = 200_000, ttl: float = 3600):
        self.max_items, self.max_chars, self.ttl = max_items, max_chars, ttl
        self._d: "OrderedDict[str, dict]" = OrderedDict()
    def put(self, key: str, value: str, source: str = "", verified: bool = False, pin: bool = False):
        secrets_guard.assert_clean(value, "memory.working")
        self._d[key] = {"value": value, "source": source, "verified": verified, "pin": pin, "ts": time.time()}
        self._d.move_to_end(key); self._evict()
    def get(self, key):
        e = self._d.get(key)
        if e and time.time() - e["ts"] <= self.ttl:
            self._d.move_to_end(key); return e["value"]
        return None
    def _chars(self): return sum(len(e["value"]) for e in self._d.values())
    def _evict(self):
        now = time.time()
        for k in [k for k, e in self._d.items() if now - e["ts"] > self.ttl and not e["pin"]]:
            del self._d[k]
        while (len(self._d) > self.max_items or self._chars() > self.max_chars):
            victim = next((k for k, e in self._d.items() if not e["pin"]), None)
            if victim is None: raise Hold("WORKING_FULL_ALL_PINNED")
            del self._d[victim]
    def consolidate(self, long: LongMemory) -> int:
        n = 0
        for k, e in list(self._d.items()):
            if e["verified"] and e["source"]:
                long.put(k, e["value"], e["source"], verified=True); n += 1
        return n
