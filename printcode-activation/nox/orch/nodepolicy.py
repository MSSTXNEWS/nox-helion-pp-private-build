"""IMP-ORCH-002/003: таймауты узла (run + idle) и Saga-обработчик ошибок. Готовность: TL1 (клон).

run_timeout — потолок общего времени; idle_timeout — потолок тишины (сбрасывается вызовом progress(), стрим не режется).
Поток Python убить нельзя: при таймауте выставляется cancel-событие (кооперативная отмена), результат отбрасывается, поднимается NodeTimeout (Hold);
узел обязан проверять cancel. Нативный kill процесса — у воркера/supervisor на K1 (TODO K1).
Saga: после исчерпания ретраев выполняются компенсации выполненных шагов в обратном порядке, затем HOLD (не тупик и не молчаливый успех);
сбой компенсации не глотается — попадает в отчёт и в журнал.
"""
from __future__ import annotations
import threading, time
from dataclasses import dataclass, field
from typing import Callable, Optional, Sequence
from ..common import Hold


class NodeTimeout(Hold):
    pass


@dataclass
class TimeoutPolicy:
    run_timeout: float = 600.0
    idle_timeout: float = 120.0
    poll: float = 0.02


class NodeContext:
    def __init__(self):
        self.cancel = threading.Event(); self._last = time.monotonic()
    def progress(self) -> None:
        self._last = time.monotonic()
    @property
    def idle_for(self) -> float:
        return time.monotonic() - self._last


def run_with_timeout(fn: Callable[[NodeContext], object], policy: TimeoutPolicy = TimeoutPolicy()):
    ctx = NodeContext(); box: dict = {}
    def target():
        try: box["ok"] = fn(ctx)
        except BaseException as e: box["err"] = e
    t = threading.Thread(target=target, daemon=True); t0 = time.monotonic(); t.start()
    while t.is_alive():
        t.join(policy.poll)
        if not t.is_alive(): break
        if time.monotonic() - t0 > policy.run_timeout:
            ctx.cancel.set(); raise NodeTimeout("NODE_RUN_TIMEOUT")
        if ctx.idle_for > policy.idle_timeout:
            ctx.cancel.set(); raise NodeTimeout("NODE_IDLE_TIMEOUT")
    if "err" in box: raise box["err"]
    return box.get("ok")


@dataclass
class SagaStep:
    name: str
    do: Callable[[], object]
    undo: Optional[Callable[[object], None]] = None
    retries: int = 1


@dataclass
class SagaReport:
    status: str                       # OK | COMPENSATED_HOLD | COMPENSATION_FAILED_HOLD
    done: list = field(default_factory=list)
    failed_step: str = ""
    error: str = ""
    compensated: list = field(default_factory=list)
    compensation_errors: list = field(default_factory=list)


def run_saga(steps: Sequence[SagaStep], journal_fn: Optional[Callable] = None, sleep: Callable = lambda s: None) -> SagaReport:
    """Не бросает при сбое шага: возвращает отчёт со статусом HOLD-вида (вызывающий обязан перевести задачу в HOLD/PARKED, не в DONE)."""
    rep = SagaReport("OK"); results: list = []
    for st in steps:
        last = None
        for attempt in range(max(1, st.retries)):
            try:
                results.append((st, st.do())); rep.done.append(st.name); last = None; break
            except Hold as h:
                last = h; break                       # Hold = безопасная остановка: ретраить нечего
            except Exception as e:
                last = e; sleep(min(2 ** attempt, 30))
        if last is not None:
            rep.failed_step, rep.error = st.name, f"{type(last).__name__}:{str(last)[:200]}"
            for s2, res in reversed(results):
                if s2.undo is None: continue
                try: s2.undo(res); rep.compensated.append(s2.name)
                except Exception as e: rep.compensation_errors.append((s2.name, f"{type(e).__name__}:{str(e)[:120]}"))
            rep.status = "COMPENSATION_FAILED_HOLD" if rep.compensation_errors else "COMPENSATED_HOLD"
            if journal_fn: journal_fn("SAGA_" + rep.status, rep.failed_step, rep.error)
            return rep
    return rep
