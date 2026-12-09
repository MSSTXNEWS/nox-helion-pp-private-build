"""CAN-BLK-059 TRUE_BACKFILL_METER + CAN-BLK-060 FG_LATENCY_SLO: приборы (только измеряют, ничего не меняют). Готовность: TL2 (K1: реальная загрузка GPU/чата).

BackfillMeter: доля времени, когда слоты заняты РЕАЛЬНЫМИ принятыми задачами (task_id из очереди), а не синтетикой/ожиданием. record(slot, task_id, seconds, real).
 Синтетика (real=False) в числитель не идёт. utilization() -> доля от slots*window. Порог 0.90 — цель канона; метрика честная: нет данных -> None.
FgLatency: p95 задержки ответа чата (передний план) по скользящему окну; SLO p95 <= slo_s; нарушение -> breach() True (воркеры уступают, см. resource_gate/chat_busy).
"""
from __future__ import annotations
from collections import deque
from typing import Optional

class BackfillMeter:
    def __init__(self, slots: int = 15):
        self.slots, self.real, self.total = slots, 0.0, 0.0
    def record(self, slot: int, task_id: str, seconds: float, real: bool = True) -> None:
        if seconds < 0 or not (0 <= slot < self.slots): raise ValueError("bad sample")
        self.total += seconds
        if real and task_id: self.real += seconds
    def utilization(self, window_s: float) -> Optional[float]:
        cap = self.slots * window_s
        return None if cap <= 0 or self.total == 0 else min(1.0, self.real / cap)

class FgLatency:
    def __init__(self, slo_s: float = 2.0, window: int = 200):
        self.slo_s, self.xs = slo_s, deque(maxlen=window)
    def record(self, seconds: float) -> None:
        if seconds >= 0: self.xs.append(seconds)
    def p95(self) -> Optional[float]:
        if len(self.xs) < 20: return None                       # мало данных -> UNKNOWN, не «в норме»
        s = sorted(self.xs); return s[min(len(s) - 1, int(0.95 * len(s)))]
    def breach(self) -> Optional[bool]:
        p = self.p95()
        return None if p is None else p > self.slo_s
