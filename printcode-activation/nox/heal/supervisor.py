"""ACT-HEAL-01 авто-рестарт упавших служб (каскад body->brain->cascade, backoff). Готовность: TL2. Связь: CAN-LOOP-013.

Из архива: vendor 06_relay_watchdog.step (CAN-CODE-015) — наблюдение + рестарт ТОЛЬКО `supervisorctl restart <allowlisted>`,
с backoff и лимитом попыток/час. Здесь адаптер: по умолчанию apply=False (WOULD_RESTART_ONLY), apply — только при refonly-флаге + guard.
Порядок рестарта соблюдает каскад: сначала body, затем brain, затем cascade.
"""
from __future__ import annotations
from ..common import Hold
from ..safety import guard, refonly, journal

ORDER = ("body", "brain", "cascade")

def _rank(svc: dict) -> int:
    layer = svc.get("layer", "cascade")
    return ORDER.index(layer) if layer in ORDER else len(ORDER)

def step(cfg: dict, state: dict, apply: bool = False) -> dict:
    cfg = dict(cfg); cfg["services"] = sorted(cfg.get("services", []), key=_rank)
    if apply:
        refonly.require_exec_permission("heal.supervisor.apply")
        d = guard.turn_check()
        if not d.allow:
            raise Hold("HEAL_GUARD:" + d.reason)
    from ..vendor_archive import load
    wd = load("06_relay_watchdog")
    out = wd.step(cfg, apply=apply, state=state)
    journal.append("HEAL_SUPERVISOR", "heal", "step", apply=apply, gates=out.get("gates_passed"))
    return out
