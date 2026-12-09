"""CAN-BLK-057 TIME_SOURCE: контроль часов 24/7 (скачок стенных часов, дрейф против монотонных, перенос назад). Готовность: TL2 (K1: NTP-источник).

ClockGuard.sample() сравнивает приращение time.time() с приращением time.monotonic(): расхождение > max_skew_s = скачок часов (NTP-шаг, ручная правка,
остановка VM). Время назад (wall < last_wall) = CLOCK_BACKWARD. На скачок TTL мандата/dead-man могли бы продлиться незаметно — поэтому
скачок -> Hold (HOLD_UNKNOWN: время ненадёжно), владелец проверяет. Внешний источник (NTP) — нативная проверка на K1: ntp_offset() принимает функцию-читатель.
"""
from __future__ import annotations
import time
from typing import Callable, Optional
from ..common import Hold, HoldUnknown

class ClockGuard:
    def __init__(self, max_skew_s: float = 5.0, wall: Callable[[], float] = time.time, mono: Callable[[], float] = time.monotonic):
        self.max_skew, self.wall, self.mono = max_skew_s, wall, mono
        self.w0, self.m0 = wall(), mono()
    def sample(self) -> dict:
        w, m = self.wall(), self.mono()
        dw, dm = w - self.w0, m - self.m0
        self.w0, self.m0 = w, m
        skew = dw - dm
        if dw < 0: raise HoldUnknown("CLOCK_BACKWARD")
        if abs(skew) > self.max_skew: raise HoldUnknown(f"CLOCK_JUMP:{skew:.1f}s")
        return {"skew_s": round(skew, 3)}

def ntp_offset(read_offset: Callable[[], Optional[float]], max_offset_s: float = 2.0) -> dict:
    """read_offset() -> смещение локальных часов от внешнего источника (с) | None (нет данных). Нет данных = HOLD_UNKNOWN, не OK."""
    try: off = read_offset()
    except Exception: off = None
    if off is None: raise HoldUnknown("NTP_UNKNOWN")
    if abs(off) > max_offset_s: raise Hold(f"NTP_OFFSET:{off:.2f}s")
    return {"offset_s": off}
