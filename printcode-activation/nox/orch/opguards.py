"""Операционные стражи оборота (storage / clock / foreground-SLO / meters) под ФЛАГАМИ владельца. Готовность: TL2 (K1: калибровка порогов).

Без подписанного state/owner_opguards.json все стражи ВЫКЛЮЧЕНЫ (ложных остановок без замеров K1 нет), но метры пишутся (только наблюдение).
Файл пишет владелец (owner_tool opguards ...), mac как у мандата; неподписанный/битый = все выключены (флаг может только ВКЛЮЧИТЬ строгость, поэтому
подмена в сторону «выкл» ничего не ослабляет сверх значения по умолчанию, а подмена «вкл» без подписи игнорируется).
Включённый страж даёт HOLD оборота (не STOP и не обход): storage CRITICAL/UNKNOWN -> HOLD; скачок часов -> HOLD_UNKNOWN; p95 чата > SLO -> YIELD.
Формат: {"storage":{"on":true,"paths":["/var/lib/nox"],"min_free_gib":5,"min_inode_frac":0.05},"clock":{"on":true,"max_skew_s":5},"fg_slo":{"on":true,"slo_s":2.0},"mac":"..."}
"""
from __future__ import annotations
import time
from typing import Callable, Optional
from ..common import Hold, HoldUnknown, state_dir, read_json
from ..safety import mandate
from ..heal import storage_guard
from ..heal.clock_guard import ClockGuard
from .meters import BackfillMeter, FgLatency

FILE = "owner_opguards.json"


def load_flags(path=None) -> dict:
    d = read_json(path or state_dir() / FILE, default=None)
    if not isinstance(d, dict) or not mandate.verify_mac(d):
        return {}
    return {k: v for k, v in d.items() if k != "mac" and isinstance(v, dict) and v.get("on") is True}


class OpGuards:
    def __init__(self, flags: Optional[dict] = None, statvfs=None, wall: Callable = time.time, mono: Callable = time.monotonic, slots: int = 15):
        self.flags = load_flags() if flags is None else flags
        self.statvfs = statvfs
        c = self.flags.get("clock")
        self.clock = ClockGuard(float(c.get("max_skew_s", 5.0)), wall, mono) if c else None
        self.fg = FgLatency(float((self.flags.get("fg_slo") or {}).get("slo_s", 2.0)))
        self.backfill = BackfillMeter(slots)

    def pre_turn(self) -> Optional[tuple]:
        """-> None (можно) | ("HOLD"|"YIELD", причина). Исключения HoldUnknown ловятся и превращаются в HOLD (fail-closed для включённых стражей)."""
        s = self.flags.get("storage")
        if s:
            kw = {"min_free_bytes": int(float(s.get("min_free_gib", 5)) * storage_guard.GIB), "min_free_inode_frac": float(s.get("min_inode_frac", 0.05))}
            if self.statvfs: kw["statvfs"] = self.statvfs
            if not storage_guard.ok_to_write([x for x in s.get("paths", [str(state_dir())])], **kw):
                return ("HOLD", "OPGUARD_STORAGE")
        if self.clock:
            try: self.clock.sample()
            except Hold as h: return ("HOLD", "OPGUARD_CLOCK:" + str(h))
        if self.flags.get("fg_slo") and self.fg.breach():
            return ("YIELD", "OPGUARD_FG_SLO")
        return None

    def record_turn(self, slot: int, task_id: str, seconds: float, real: bool) -> None:
        try: self.backfill.record(max(0, min(slot, self.backfill.slots - 1)), task_id, seconds, real)
        except ValueError: pass

    def record_fg(self, seconds: float) -> None:
        self.fg.record(seconds)
