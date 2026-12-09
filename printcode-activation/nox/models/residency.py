"""Резидентность и АДАПТИВНЫЙ ГОРЯЧИЙ НАБОР (решение владельца/архитектора; CAN-CASC-012, CAN-OPUS-001 уточнён): в VRAM+RAM — ТОЛЬКО горячий набор под текущую задачу, на диске — тёплые (WARM), холодных (COLD) нет нигде.
Готовность: TL1 (клон); живые замеры/загрузка — K1. Имена моделей и матрица HOT/WARM — HOLD владельца; здесь СХЕМА.
 * Пул советников 2..4 (порядок: r1, r2 — рассуждение; srch — поиск; r4 — доп. рассуждение/доменный). Сложность задачи (Шаг 0, orch/complexity.py) выбирает АКТИВНЫЙ набор: simple=2 (r1,r2), medium=3 (+srch), hard=4 (+r4).
   Горячий набор = активные советники + критик + сборщик (всегда) ; быстрая модель подсказчика (fast) — всегда горячая. Остальные советники пула — WARM на диске (быстрая подгрузка), НЕ удаляются; всё вне HOT/WARM — retention (самоудаление с проверенным источником).
 * ДИАЛОГ (чат активен или простой < 60 с): горячий набор в VRAM+RAM -> ответ без ожидания загрузки; смена сложности = plan_active(level): promote нужных из WARM, demote лишних в WARM (веса не удаляются).
 * САМОДОПИСАНИЕ (простой >= 60 с, гистерезис 30 с): ВСЕ роли каскада HOT->WARM на диск (демотировать можно только если веса уже лежат на диске); остаётся горячей только fast; карту+ОЗУ занимает рой AUTO (ступень 1->15).
 * ВОЗВРАТ: рой уступает НЕМЕДЛЕННО (swarm_pause); fast отвечает мгновенно (instant_ready), нужные роли подгружаются из WARM (promote) для полного каскада; answer_ready() честно False, пока набор не НАБЛЮДАЕМО HOT (HOLD_ADVISORS_WARMING, без фиктивного «мгновенно»).
Гарантии: план чистый (plan_step/plan_active), исполнение — apply() только под refonly(EXEC_ENABLED_BY_OWNER)+guard.turn_check; операции только promote/demote/swarm_pause/swarm_resume (удаления нет: assert); STOP — рой=0 и заморозка смен режима (fail-closed);
hint_activity() — упреждающий возврат (TTL 30 с); return_deadline_s — ЗАМЕР K1 (None = HOLD_NATIVE_EVIDENCE)."""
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
N_ADV_MIN, N_ADV_MAX = 2, 4
LEVELS = {"simple": 2, "medium": 3, "hard": 4}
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
                 return_deadline_s: Optional[float] = None, level: str = "simple", idle_s: float = IDLE_ENTER_SWARM, dwell_s: float = MIN_DWELL_S, wave_roles_warm: bool = False):
        if level not in LEVELS: raise HoldUnknown("BAD_LEVEL")
        self.reg, self.adv, self.on_disk, self.clock, self.deadline, self.level = registry, tuple(advisors), on_disk, clock, return_deadline_s, level
        self.idle_s, self.dwell_s, self.wave_roles_warm = float(idle_s), float(dwell_s), bool(wave_roles_warm)           # дефолты 60/30 с; конфиг владельца может сменить
        self.resident: tuple = (); self.extra_pinned: tuple = (); self.fast: Optional[str] = None; self.fast_hot: set = set()
        self.mode = "DIALOG"; self.since = clock(); self.observed_hot: set = set(); self._hint = False; self.validate()

    # ---- валидация назначения ----
    def validate(self) -> None:
        if not (N_ADV_MIN <= len(self.adv) <= N_ADV_MAX) or len(set(self.adv)) != len(self.adv): raise HoldUnknown(f"ADVISORS_NOT_DESIGNATED:need_{N_ADV_MIN}_to_{N_ADV_MAX}_distinct")
        for n in self.adv:
            m = self.reg.get(n)                                    # неизвестная = HoldUnknown
            if license_class(m) != "AUTO_OK" or not _SHA40.fullmatch(m.revision or ""): raise HoldUnknown("ADVISOR_SOURCE_UNVERIFIED:" + n)
            if m.tier == "COLD": raise HoldUnknown("ADVISOR_COLD:" + n)
            m.pinned = True

    def designate_roles(self, critic: str, assembler: str) -> None:
        """Критик и сборщик каскада -> HOT_PINNED вместе с 3 советниками (5 ролей). Имена назначает владелец; та же проверка источника/лицензии; не COLD; критик != советники != сборщик."""
        if critic == assembler or critic in self.adv or assembler in self.adv: raise HoldUnknown("ROLES_NOT_DISTINCT")
        for n in (critic, assembler):
            m = self.reg.get(n)
            if license_class(m) != "AUTO_OK" or not _SHA40.fullmatch(m.revision or ""): raise HoldUnknown("ROLE_SOURCE_UNVERIFIED:" + n)
            if m.tier == "COLD": raise HoldUnknown("ROLE_COLD:" + n)
        for n in (critic, assembler): self.reg.get(n).pinned = True
        self.extra_pinned = (critic, assembler)
    def designate_fast(self, name: str) -> None:
        """Лёгкая быстрая модель подсказчика (/api/draft) из горячего пула: назначает владелец; тот же контроль источника; закрепляется (не вытесняется), но НЕ входит в 5 ролей каскада и не блокирует ответ."""
        m = self.reg.get(name)
        if license_class(m) != "AUTO_OK" or not _SHA40.fullmatch(m.revision or ""): raise HoldUnknown("FAST_SOURCE_UNVERIFIED:" + name)
        if m.tier == "COLD": raise HoldUnknown("FAST_COLD:" + name)
        m.pinned = True; self.fast = name
    def designate_resident(self, *names: str) -> None:
        """Всегда-HOT роли (тело body, держатель суперконтекста context): входят в целевой горячий набор и защищены от retention/evict; в простое НЕ демотируются (резидентны по плану)."""
        for n in names: self.reg.get(n).pinned = True
        self.resident = tuple(dict.fromkeys(names))
    def pinned_roles(self) -> tuple: return tuple(self.adv) + tuple(self.extra_pinned) + tuple(self.resident)

    def hint_activity(self) -> None: self._hint = self.clock() or 1e-9           # «владелец печатает»: упреждающий возврат

    # ---- адаптивный горячий набор ----
    def active_advisors(self, level: Optional[str] = None) -> tuple:
        return self.adv[:min(LEVELS[level or self.level], len(self.adv))]
    def capped(self, level: str) -> bool: return LEVELS[level] > len(self.adv)          # пул меньше, чем просит сложность: честно отмечается
    def target_hot(self, level: Optional[str] = None) -> tuple:
        """Горячий набор: активные советники + (критик/сборщик, если не «волнами из WARM») + резидентные (body/context). fast проверяется отдельно (instant_ready)."""
        return self.active_advisors(level) + (() if self.wave_roles_warm else tuple(self.extra_pinned)) + tuple(self.resident)
    def advisors_hot(self) -> bool:
        return all(self.reg.get(n).tier == "HOT" and n in self.observed_hot for n in self.target_hot())
    def instant_ready(self) -> bool:
        """fast (крошечная модель подсказчика) горячая и наблюдаема -> мгновенное подтверждение/подсказка даже пока основной набор подгружается из WARM."""
        return self.mode != "STOPPED" and bool(self.fast) and self.reg.get(self.fast).tier == "HOT" and self.fast in self.fast_hot
    def set_level(self, level: str) -> None:
        if level not in LEVELS: raise HoldUnknown("BAD_LEVEL")
        self.level = level
    def plan_active(self, level: str) -> Plan:
        """Перестроить горячий набор под сложность: promote нужных из WARM, demote лишних советников в WARM (только если веса на диске). Режим не меняет."""
        if stop.is_stopped(): return Plan("STOPPED", [], 0, "STOP")
        want = set(self.target_hot(level)); ops = [{"op": "promote", "model": n} for n in self.target_hot(level) if self.reg.get(n).tier != "HOT"]
        ops += [{"op": "demote", "model": n} for n in self.adv if n not in want and self.reg.get(n).tier == "HOT" and self.on_disk(n)]
        return Plan(self.mode, ops, 0, f"ACTIVE_SET:{level}")

    def ready_for(self, level: str) -> dict:
        """Готовность горячего набора ИМЕННО под уровень сложности (2/3/4 советника + критик + сборщик + подсказчик)."""
        if level not in LEVELS: raise HoldUnknown("BAD_LEVEL")
        if self.mode == "STOPPED": return {"ready": False, "why": "STOPPED", "instant": False, "level": level}
        ok = all(self.reg.get(n).tier == "HOT" and n in self.observed_hot for n in self.target_hot(level)); inst = self.instant_ready()
        why = "ADVISORS_RESIDENT" if ok else ("HOLD_ADVISORS_WARMING" if self.mode in ("RETURNING", "DIALOG") else "SWARM_MODE_ADVISORS_ON_DISK")
        return {"ready": ok, "why": why, "instant": inst, "level": level, "need": [n for n in self.target_hot(level) if not (self.reg.get(n).tier == "HOT" and n in self.observed_hot)]}

    def answer_ready(self) -> dict:
        if self.mode == "STOPPED": return {"ready": False, "why": "STOPPED", "instant": False}
        inst = self.instant_ready()
        if self.advisors_hot(): return {"ready": True, "why": "ADVISORS_RESIDENT", "instant": inst, "level": self.level}
        return {"ready": False, "why": "HOLD_ADVISORS_WARMING" if self.mode in ("RETURNING", "DIALOG") else "SWARM_MODE_ADVISORS_ON_DISK", "instant": inst, "level": self.level}

    # ---- чистый план ----
    def plan_step(self, m: Metrics) -> Plan:
        if stop.is_stopped(): return Plan("STOPPED", [], 0, "STOP")
        now = self.clock(); activity = m.chat_busy or bool(self._hint and 0 <= now - self._hint < HINT_TTL_S) or m.idle_seconds < self.idle_s
        cascade = tuple(self.adv) + tuple(self.extra_pinned)
        if activity:
            need = [{"op": "promote", "model": n} for n in self.target_hot() if self.reg.get(n).tier != "HOT"]
            if self.mode == "SWARM": return Plan("RETURNING", [{"op": "swarm_pause", "model": None}] + need, 0, "OWNER_ACTIVE")          # рой уступает первым, затем подъём из WARM
            return Plan("RETURNING" if need else "DIALOG", need, 0, "OWNER_ACTIVE")
        # простой >= порога: все роли каскада HOT->WARM, горячей остаётся только fast
        if self.mode in ("DIALOG", "RETURNING"):
            if now - self.since < self.dwell_s: return Plan(self.mode, [], 0, "HYSTERESIS_DWELL")
            hot = [n for n in cascade if self.reg.get(n).tier == "HOT"]; blocked = [n for n in hot if not self.on_disk(n)]
            if blocked: return Plan(self.mode, [], 0, "HOLD_ADVISOR_NOT_ON_DISK:" + ",".join(blocked))        # единственную копию не выгружаем
            return Plan("SWARM", [{"op": "demote", "model": n} for n in hot] + [{"op": "swarm_resume", "model": None}], 1, "IDLE>=60")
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
        if not str(plan.reason).startswith("ACTIVE_SET"): self._hint = False
        journal.append("RESIDENCY", "residency", f"{plan.mode}:{plan.reason}", done=len(done), failed=len(failed))
        return {"mode": self.mode, "done": done, "failed": failed, "swarm_cap": 0 if failed else plan.swarm_cap}

    def _switch(self, mode: str) -> None:
        if mode != self.mode: self.mode, self.since = mode, self.clock()
        if mode == "RETURNING" and self.advisors_hot(): self.mode = "DIALOG"; self.since = self.clock()

    def mark_observed(self, hot_names) -> None:
        """Наблюдение (probe K1/внешний зонд): какие советники реально в VRAM+RAM. До наблюдения answer_ready() = False (declared != observed, RULE-410)."""
        self.observed_hot = {n for n in hot_names if n in self.pinned_roles()}; self.fast_hot = {n for n in hot_names if n == self.fast}
