"""Постоянная осознанность 24/7 (функциональная, CAN-PRIN-020: не литеральное сознание): фоновый цикл держит «в сознании» контекст, состояние, цели и резидентность советников,
чтобы ответ владельцу был готов сразу. Готовность: TL1 (клон; бесконечный цикл на K1 — по флагу владельца).
tick() — один такт (чистое чтение + запись снимка state/awareness.json); run_forever() НЕ вызывается при импорте, требует EXEC_ENABLED_BY_OWNER, на каждом такте guard.turn_check:
STOP/мандат/ядро -> цикл останавливается (fail-closed), снимок помечается PAUSED и НЕ заявляет «в сознании». Преемпция ДИАЛОГ<->РОЙ — nox.models.residency (apply под флагом + guard).
fresh(max_age): снимок не старше max_age; ready_for_owner(): fresh + 3 советника наблюдаемо HOT. Ничего не запускает, не пишет в защищённое ядро."""
from __future__ import annotations
from typing import Callable, Optional
from ..common import Hold, state_dir, now, atomic_write_json, read_json, sha256_text
from ..safety import guard, refonly, stop

HONESTY = "функциональное состояние; без заявлений о сознании"


class Awareness:
    def __init__(self, residency=None, admin=None, working=None, selfmodel=None, clock: Callable[[], float] = now, max_age: float = 120.0):
        self.res, self.admin, self.working, self.selfmodel, self.clock, self.max_age = residency, admin, working, selfmodel, clock, max_age
        self.last: Optional[dict] = None

    def tick(self, metrics=None) -> dict:
        d = guard.turn_check()
        snap = {"ts": self.clock(), "honesty": HONESTY}
        if not d.allow:
            snap.update(status="PAUSED", reason=d.reason, mode=d.mode)
        else:
            goals = []
            if self.admin is not None:
                try: goals = [str(g)[:80] for g in self.admin.candidates(limit=5)]
                except Exception as e: goals = [f"UNAVAILABLE:{type(e).__name__}"]
            ctx = sorted(getattr(self.working, "_d", {}).keys())[:50] if self.working is not None else []
            rd = self.res.answer_ready() if self.res is not None else {"ready": False, "why": "NO_RESIDENCY"}
            snap.update(status="AWARE", goals=goals, context_keys=ctx, context_sha=sha256_text("|".join(ctx)), residency_mode=getattr(self.res, "mode", None), answer_ready=rd,
                        owner_active=bool(metrics and (metrics.chat_busy or metrics.idle_seconds < 60)),
                        self_model=self.selfmodel.snapshot() if self.selfmodel is not None else None)
        self.last = snap; atomic_write_json(state_dir() / "awareness.json", snap); return snap

    def snapshot(self) -> dict:
        s = self.last or read_json(state_dir() / "awareness.json", default=None) or {}
        return {**s, "fresh": self.fresh(s)}

    def fresh(self, s: Optional[dict] = None) -> bool:
        s = s if s is not None else (self.last or {})
        return bool(s) and s.get("status") == "AWARE" and 0 <= self.clock() - s.get("ts", 0) <= self.max_age

    def ready_for_owner(self) -> dict:
        s = self.snapshot()
        if not s.get("fresh"): return {"ready": False, "why": "AWARENESS_STALE_OR_PAUSED"}
        rd = s.get("answer_ready") or {}
        return {"ready": bool(rd.get("ready")), "why": rd.get("why", "UNKNOWN")}

    def run_forever(self, metrics_fn, executor, sleep: Callable[[float], None], period: float = 5.0, max_ticks: Optional[int] = None, overlay: Optional[Callable] = None) -> dict:
        """overlay — liveness.OwnerPort.overlay: клиентский сигнал простоя 60 с (только ужесточает допуск рою; без сигнала метрики не меняются)."""
        refonly.require_exec_permission("awareness.run_forever")
        n = 0; plan_log = []
        while max_ticks is None or n < max_ticks:
            m = metrics_fn(); m = overlay(m) if overlay else m; snap = self.tick(m); n += 1
            if snap["status"] != "AWARE" or stop.is_stopped(): return {"ticks": n, "stopped": True, "reason": snap.get("reason", "STOP")}
            if self.res is not None:
                plan = self.res.plan_step(m)
                if plan.ops or plan.mode != self.res.mode:
                    try: plan_log.append(self.res.apply(plan, executor))
                    except Hold as h: return {"ticks": n, "stopped": True, "reason": str(h)}
            sleep(period)
        return {"ticks": n, "stopped": False, "applied": len(plan_log)}
