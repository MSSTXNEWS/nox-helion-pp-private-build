"""Резидентность советников суперконтекста и преемпция ДИАЛОГ <-> САМОДОПИСАНИЕ (правило владельца). Готовность: TL1 (клон); живые замеры/загрузка — K1.

ДИАЛОГ (чат активен или простой < 60 с): 3 советника HOT (VRAM+RAM) -> мгновенный осмысленный ответ через внутренний каскад.
САМОДОПИСАНИЕ (простой >= 60 с, гистерезис): советники демотируются HOT->WARM (на ДИСК; веса НЕ удаляются), ресурсы занимает рой (ступень 1->15).
ВОЗВРАТ: любое действие владельца -> рой уступает НЕМЕДЛЕННО (checkpoint, ступень 0), советники WARM->HOT; ответ разрешён только когда все 3 НАБЛЮДАЕМО HOT.
Гарантии/границы:
 * план чистый (plan_step), исполнение — apply() только под refonly(EXEC_ENABLED_BY_OWNER)+guard.turn_check; executor инъектируется; операции только promote/demote/swarm_*; удаления нет (assert);
 * демотировать можно ТОЛЬКО если веса уже лежат на диске (on_disk) — единственную копию из памяти не «выгружаем в никуда»;
 * имена 3 советников назначает владелец (не выдуманы): иное число/неизвестная модель/неверифицированный источник = HOLD_UNKNOWN;
 * STOP/мандат: рой=0, смена режимов замораживается (fail-closed), советники остаются как есть; деградировать к SWARM при STOP нельзя;
 * hint_activity() — упреждающий возврат по сигналу «владелец печатает» до отправки сообщения;
 * реальное время возврата (return_deadline_s) — ЗАМЕР K1: пока не измерено, answer_ready() честно False в RETURNING (HOLD_NATIVE_EVIDENCE), без фиктивного «мгновенно».
"""
from __future__ import annotations
import time
from dataclasses import dataclass, field
from typing import Callable, Optional
from ..common import Hold, HoldUnknown
from ..safety import guard, journal, refonly, stop
from ..orch.resource_gate import Metrics
from .absorb import Registry, license_class, _SHA40

IDLE_ENTER_SWARM = 60.0      # правило владельца: простой чата > 60 с
HINT_TTL_S = 30.0            # упреждающий сигнал «владелец вернулся/печатает» живёт не дольше (иначе зависший hint вечно блокировал бы рой)
MIN_DWELL_S = 30.0           # гистерезис: не переключаться чаще, чем раз в 30 с (кроме возврата к диалогу — он НИКОГДА не задерживается)
N_ADVISORS = 3
MODES = ("DIALOG", "SWARM", "RETURNING", "STOPPED")
OPS = ("promote", "demote", "swarm_pause", "swarm_resume")


@dataclass
class Plan:
    mode: str
    ops: list = field(default_factory=list)       # [{"op","model"|None}]
    swarm_cap: int = 0                             # допустимая ступень роя (0 = рой стоит)
    reason: str = ""


class Residency:
    def __init__(self, registry: Registry, advisors, on_disk: Callable[[str], bool], clock: Callable[[], float] = time.time,
                 return_deadline_s: Optional[float] = None):
        self.reg, self.adv, self.on_disk, self.clock, self.deadline = registry, tuple(advisors), on_disk, clock, return_deadline_s
        self.mode = "DIALOG"; self.since = clock(); self.observed_hot: set = set(); self._hint = False; self.validate()

    # ---- валидация назначения ----
    def validate(self) -> None:
        if len(self.adv) != N_ADVISORS or len(set(self.adv)) != N_ADVISORS: raise HoldUnknown(f"ADVISORS_NOT_DESIGNATED:need_{N_ADVISORS}_distinct")
        for n in self.adv:
            m = self.reg.get(n)                                    # неизвестная = HoldUnknown
            if license_class(m) != "AUTO_OK" or not _SHA40.fullmatch(m.revision or ""): raise HoldUnknown("ADVISOR_SOURCE_UNVERIFIED:" + n)
            if m.tier == "COLD": raise HoldUnknown("ADVISOR_COLD:" + n)
            m.pinned = True

    def hint_activity(self) -> None: self._hint = self.clock() or 1e-9           # «владелец печатает»: упреждающий возврат

    def advisors_hot(self) -> bool:
        return all(self.reg.get(n).tier == "HOT" and n in self.observed_hot for n in self.adv)

    def answer_ready(self) -> dict:
        if self.mode == "STOPPED": return {"ready": False, "why": "STOPPED"}
        if self.advisors_hot(): return {"ready": True, "why": "ADVISORS_RESIDENT"}
        return {"ready": False, "why": "HOLD_ADVISORS_WARMING" if self.mode in ("RETURNING", "DIALOG") else "SWARM_MODE_ADVISORS_ON_DISK"}

    # ---- чистый план ----
    def plan_step(self, m: Metrics) -> Plan:
        if stop.is_stopped(): return Plan("STOPPED", [], 0, "STOP")
        now = self.clock(); activity = m.chat_busy or bool(self._hint and 0 <= now - self._hint < HINT_TTL_S) or m.idle_seconds < IDLE_ENTER_SWARM
        if activity:
            if self.mode == "SWARM": return Plan("RETURNING", [{"op": "swarm_pause", "model": None}] + [{"op": "promote", "model": n} for n in self.adv], 0, "OWNER_ACTIVE")   #
            ops = [{"op": "promote", "model": n} for n in self.adv if self.reg.get(n).tier != "HOT"]
            return Plan("RETURNING" if ops else "DIALOG", ops, 0, "OWNER_ACTIVE")
        # простой >= порога
        if self.mode in ("DIALOG", "RETURNING"):
            if now - self.since < MIN_DWELL_S: return Plan(self.mode, [], 0, "HYSTERESIS_DWELL")
            blocked = [n for n in self.adv if not self.on_disk(n)]
            if blocked: return Plan(self.mode, [], 0, "HOLD_ADVISOR_NOT_ON_DISK:" + ",".join(blocked))        # единственную копию не выгружаем
            return Plan("SWARM", [{"op": "demote", "model": n} for n in self.adv] + [{"op": "swarm_resume", "model": None}], 1, "IDLE>=60")
        return Plan("SWARM", [], 1, "SWARM_CONTINUES")

    # ---- исполнение (только под флагом владельца) ----
    def apply(self, plan: Plan, executor: Callable[[str, Optional[str]], bool]) -> dict:
        refonly.require_exec_permission("residency.apply")
        d = guard.turn_check()
        if not d.allow: raise Hold("RESIDENCY_GUARD:" + d.reason)
        done, failed = [], []
        for o in plan.ops:
            if o["op"] not in OPS: raise Hold("RESIDENCY_OP_FORBIDDEN:" + str(o["op"]))              # никаких delete/unlink
            if o["op"] == "demote" and not self.on_disk(o["model"]): failed.append(o); continue       # перепроверка перед выгрузкой
            ok = bool(executor(o["op"], o["model"]))
            if not ok: failed.append(o); continue
            if o["op"] == "promote": self.reg.get(o["model"]).tier = "HOT"; self.observed_hot.add(o["model"])
            elif o["op"] == "demote": self.reg.get(o["model"]).tier = "WARM"; self.observed_hot.discard(o["model"])
            done.append(o)
        if failed and any(o["op"] == "demote" for o in failed): plan = Plan(self.mode, plan.ops, 0, "DEMOTE_FAILED")
        else: self._switch(plan.mode)
        self._hint = False
        journal.append("RESIDENCY", "residency", f"{plan.mode}:{plan.reason}", done=len(done), failed=len(failed))
        return {"mode": self.mode, "done": done, "failed": failed, "swarm_cap": 0 if failed else plan.swarm_cap}

    def _switch(self, mode: str) -> None:
        if mode != self.mode: self.mode, self.since = mode, self.clock()
        if mode == "RETURNING" and self.advisors_hot(): self.mode = "DIALOG"; self.since = self.clock()

    def mark_observed(self, hot_names) -> None:
        """Наблюдение (probe K1/внешний зонд): какие советники реально в VRAM+RAM. До наблюдения answer_ready() = False (declared != observed, RULE-410)."""
        self.observed_hot = {n for n in hot_names if n in self.adv}
