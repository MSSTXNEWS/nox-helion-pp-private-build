"""КАСКАД (CAN-LAYER-019): роутер -> советники -> критик -> fuser -> ответ + упорядоченный подъём body->brain->cascade. Готовность: TL2 (K1).

Часть 1 — Cascade: типизированные состояния между стадиями, провенанс на утверждении, события AG-UI. Советники/критик/fuser — nox.council.
Часть 2 — Bringup: порядок поднятия служб body -> brain -> cascade с health-хуками; провал стадии -> откат уже поднятых (обратный порядок).
Роли без резидентной службы (stt/tts/ocr/segment/visfeat/summarizer/pairrank/jailbreak/factcheck) остаются ACTIVE как вызываемые роли.
Подъём исполняется через инъектируемый starter (закрыт refonly); здесь — логика порядка/здоровья.
"""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from typing import Callable, Iterator, Optional
from ..common import Hold
from ..council import events as E
from ..council.council import Council
from ..safety import guard, refonly, journal

ORDER = ("body", "brain", "cascade", "web", "bridge")   # web = веб-слой (документ 3), bridge = мост (relay/control)
ROLES_WITHOUT_SERVICE = ("stt", "tts", "ocr", "segment", "visfeat", "summarizer", "pairrank", "jailbreak", "factcheck")

# ---- 1. стадии каскада ----
@dataclass
class Routed:
    question: str; route: str; needs_council: bool

def route(q: str) -> Routed:
    """Роутер: простые вопросы — прямой ответ одной моделью; спорные/ответственные — консилиум."""
    heavy = bool(re.search(r"(?i)\b(почему|сравни|сравнение|риск|безопасн|лиценз|архитектур|стоит ли|выбрать|doc|spec)\b", q)) or len(q) > 300
    return Routed(q, "council" if heavy else "direct", heavy)

class Cascade:
    def __init__(self, council: Council, direct: Optional[Callable[[str], str]] = None):
        self.council, self.direct = council, direct
    def run(self, q: str) -> Iterator[dict]:
        r = route(q)
        yield E.ev("STATE_SNAPSHOT", snapshot={"stage": "router", "route": r.route})
        if r.needs_council or self.direct is None:
            yield from self.council.deliberate(q)      # советники -> критик -> fuser -> ответ
        else:
            rid, mid = E.run_id(), E.run_id()
            yield E.ev("RUN_STARTED", runId=rid)
            try: text = self.direct(q)
            except Hold as h:
                yield E.ev("RUN_ERROR", message=str(h), code="HOLD"); return
            yield E.ev("TEXT_MESSAGE_START", messageId=mid, role="assistant")
            yield E.ev("TEXT_MESSAGE_CONTENT", messageId=mid, delta=text)
            yield E.ev("TEXT_MESSAGE_END", messageId=mid)
            yield E.ev("RUN_FINISHED", runId=rid, result={"status": "ANSWER"})

# ---- 2. упорядоченный подъём ----
@dataclass
class Layer:
    name: str                       # body|brain|cascade|web|bridge
    services: tuple                 # имена служб supervisor (nox_*)
    health: Callable[[], bool]      # хук здоровья (инъектируется)

@dataclass
class BringupResult:
    ok: bool
    started: list = field(default_factory=list)
    failed_layer: str = ""
    rolled_back: list = field(default_factory=list)

def plan(layers: list) -> list:
    """Порядок подъёма: строго body -> brain -> cascade -> web -> bridge (остальное после)."""
    return sorted(layers, key=lambda l: ORDER.index(l.name) if l.name in ORDER else len(ORDER))

def ordered_bringup(layers: list, start: Callable[[str], int], stop_svc: Callable[[str], int],
                    health_tries: int = 5, sleep: Callable[[float], None] = lambda s: None) -> BringupResult:
    refonly.require_exec_permission("cascade.ordered_bringup")
    d = guard.turn_check()
    if not d.allow: raise Hold("BRINGUP_GUARD:" + d.reason)
    res = BringupResult(True)
    for layer in plan(layers):
        for svc in layer.services:
            if start(svc) != 0:
                return _rollback(res, layer.name, stop_svc)
            res.started.append(svc)
        for i in range(health_tries):                    # health-хук слоя
            if layer.health(): break
            sleep(2 ** i)
        else:
            return _rollback(res, layer.name, stop_svc)
        journal.append("BRINGUP_LAYER_OK", "cascade", layer.name)
    return res

def _rollback(res: BringupResult, layer: str, stop_svc) -> BringupResult:
    res.ok, res.failed_layer = False, layer
    for svc in reversed(res.started):                    # обратный порядок
        stop_svc(svc); res.rolled_back.append(svc)
    journal.append("BRINGUP_ROLLBACK", "cascade", layer, rolled_back=",".join(res.rolled_back))
    return res
