"""ACT-RUN-03 Пул воркеров ×N (и ACT-RUN-04 чат-первым). Готовность: TL2 (K1: масштабирование по ступеням).

Воркер: получает назначение -> строит в песочнице (инъектируемый builder) -> рапортует. Воркер НЕ знает про prod.
Чат-первым: перед каждым квантом работы проверяется chat_busy(); при занятости воркер отдаёт квант (yield) и возвращает назначение.
Реальных процессов не создаёт (reference-only): пул — логический, N = текущая ступень лестницы.
"""
from __future__ import annotations
import time
from dataclasses import dataclass, field
from typing import Callable, Optional
from ..common import Hold
from .taskadmin import TaskAdmin, Assignment

BuildFn = Callable[[Assignment], dict]

@dataclass
class WorkerReport:
    worker: str; task_id: str; status: str; detail: dict = field(default_factory=dict)

class Worker:
    def __init__(self, name: str, admin: TaskAdmin, build: BuildFn, chat_busy: Callable[[], bool] = lambda: False):
        self.name, self.admin, self.build, self.chat_busy = name, admin, build, chat_busy
    def run_once(self, task_id: str, revision: str) -> WorkerReport:
        if self.chat_busy():
            return WorkerReport(self.name, task_id, "YIELD_TO_CHAT")
        a = self.admin.claim(task_id, revision, self.name)
        try:
            out = self.build(a)
        except Hold as h:
            self.admin.complete(a, "", ok=False)
            return WorkerReport(self.name, task_id, "HOLD", {"reason": str(h)})
        except Exception as e:
            self.admin.complete(a, "", ok=False)
            return WorkerReport(self.name, task_id, "ERROR", {"error": type(e).__name__})
        return WorkerReport(self.name, task_id, "BUILT", {"assignment": a, **out})

class WorkerPool:
    """Логический пул: размер = ступень. Рост/спад задаёт Ladder (resource_gate)."""
    def __init__(self, admin: TaskAdmin, build: BuildFn, chat_busy=lambda: False):
        self.admin, self.build, self.chat_busy = admin, build, chat_busy
        self.workers: list[Worker] = []
    def resize(self, n: int) -> int:
        while len(self.workers) < n:
            self.workers.append(Worker(f"w{len(self.workers)+1:02d}", self.admin, self.build, self.chat_busy))
        del self.workers[n:]
        return len(self.workers)
    def dispatch(self, blocked=()) -> list:
        """Раздать по одному ID каждому воркеру (без дублей — claim атомарен)."""
        reports = []
        cands = self.admin.candidates(limit=len(self.workers), blocked=blocked)
        for w, c in zip(self.workers, cands):
            reports.append(w.run_once(c["task_id"], c["revision"]))
        return reports
