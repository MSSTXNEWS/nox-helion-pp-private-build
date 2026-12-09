"""ПУЛ N воркеров самодописания (ступени 1->3->6->10->15). Готовность: TL2 (K1: N параллельных оборотов на живых моделях).

Контроллер каждые `interval` секунд считает допустимую ступень: min(Ladder по метрикам [рост на одну ступень, спад сразу],
потолок владельца state/STEP_CAP); чат владельца занят -> активен 1 воркер. Воркер i работает, пока i < ступени; иначе спит.
Каждый воркер — свой NoxLoop (свой TaskAdmin/sqlite-соединение, создаётся в потоке воркера): атомарная выдача ID без дублей
обеспечивает claim (BEGIN IMMEDIATE + fence). Все предохранители проверяются каждым воркером каждый оборот (guard.turn_check):
STOP/SAFE_MODE/исчерпание мандата у любого воркера останавливает весь пул и возвращает WAITING_OWNER (авто-обхода нет).
Побочные эффекты закрыты refonly (run() требует флага владельца). Потоки, не процессы: общий журнал/мандат защищены file_lock.
"""
from __future__ import annotations
import threading, time
from typing import Callable, Optional
from ..common import Hold
from ..safety import guard, refonly
from . import resource_gate
from .loop import NoxLoop, owner_step_cap

class PoolLoop:
    def __init__(self, slot_factory: Callable[[int], NoxLoop], metrics_fn: Callable[[], "resource_gate.Metrics"],
                 step_cap_fn: Callable[[], int] = owner_step_cap, interval: float = 5.0, max_slots: int = 15,
                 sleep_unit: float = 1.0, hub=None):
        self.hub, self._chat_prev = hub, False                  # общий хаб-шина (nox/orch/hub.py): команда роя + статусы; None = без шины
        self.factory, self.metrics_fn, self.cap_fn = slot_factory, metrics_fn, step_cap_fn
        self.interval, self.max_slots, self.sleep_unit = interval, max_slots, sleep_unit
        self.ladder = resource_gate.Ladder(1)
        self.n_active = 0
        self.halt_reason = ""
        self._halt = threading.Event()
        self._lock = threading.Lock()
        self.stats = {"turns": 0, "by_status": {}, "errors": []}
        self.max_turns: Optional[int] = None

    # ---- управление ----
    def halt(self, reason: str) -> None:
        with self._lock:
            if not self.halt_reason: self.halt_reason = reason
        self._halt.set()

    def _hub(self, topic: str, sender: str, kind: str, body: str) -> None:
        if self.hub is None: return
        try: self.hub.publish(topic, sender, kind, body)
        except Hold: pass                                       # шина закрыта/STOP: пул сам остановится по guard

    def _record(self, i: int, status: str) -> None:
        self._hub("swarm", f"w{i+1:02d}", "result", status)
        with self._lock:
            self.stats["turns"] += 1
            d = self.stats["by_status"]; d[status] = d.get(status, 0) + 1
            if self.max_turns is not None and self.stats["turns"] >= self.max_turns:
                if not self.halt_reason: self.halt_reason = "MAX_TURNS"
                self._halt.set()

    def _slot_main(self, i: int) -> None:
        try:
            loop = self.factory(i)                          # соединения/сервисы создаются в потоке воркера
        except BaseException as e:                          # не удалось поднять слот -> весь пул стоп (fail-closed)
            self.stats["errors"].append(f"slot{i}:{type(e).__name__}"); self.halt(f"SLOT_INIT_FAILED:{i}:{type(e).__name__}"); return
        idle = 0
        while not self._halt.is_set():
            if i >= self.n_active:
                self._halt.wait(self.sleep_unit); continue
            r = loop.run_turn()
            self._record(i, r.status)
            if r.status in ("STOPPED", "SAFE_MODE") or r.detail.get("mandate"):
                self.halt("WAITING_OWNER:" + (r.detail.get("reason") or r.detail.get("mandate", r.status))); break
            idle = idle + 1 if r.status in ("IDLE", "YIELD", "HOLD") else 0
            self._halt.wait(min(300, self.sleep_unit * 2 ** min(idle, 8)) if idle else self.sleep_unit)

    def _controller_tick(self) -> int:
        d = guard.turn_check()                              # контроллер сам проверяет предохранители (не ждёт, пока их увидит воркер)
        if not d.allow:
            self.n_active = 0
            self.halt("WAITING_OWNER:" + (d.reason or d.mode))
            return 0
        m = self.metrics_fn()
        cap = min(self.cap_fn(), self.max_slots)
        step = min(self.ladder.update(m), cap)
        self.ladder.step = min(self.ladder.step, max(cap, 1))   # ступень растёт только под потолком владельца: снятие потолка не даёт скачка 1->15
        if m.chat_busy:
            step = min(step, 1)                             # чат владельца первым
            if not self._chat_prev and self.hub is not None: self._hub("owner", "owner", "yield", "chat_busy")
        self._chat_prev = bool(m.chat_busy)
        self.n_active = step
        return step

    def run(self, max_turns: Optional[int] = None) -> str:
        """Блокирующий запуск пула. Возврат: 'WAITING_OWNER:<причина>' | 'MAX_TURNS'. Требует снятия reference-only."""
        refonly.require_exec_permission("pool.run")
        self.max_turns = max_turns
        if self.hub is not None:
            for k in range(self.max_slots): self.hub.register(f"w{k+1:02d}")
        threads = [threading.Thread(target=self._slot_main, args=(i,), name=f"nox-slot-{i+1:02d}", daemon=True) for i in range(self.max_slots)]
        for t in threads: t.start()
        try:
            while not self._halt.is_set():
                self._controller_tick()
                self._halt.wait(self.interval)
        except BaseException as e:
            self.halt("CONTROLLER_" + type(e).__name__)
            raise
        finally:
            self._halt.set()
            for t in threads: t.join(timeout=30)
        return self.halt_reason or "HALTED"
