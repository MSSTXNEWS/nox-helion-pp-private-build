"""ACT-SAFE-01..12 сводный проверяющий оборота петли. Готовность: TL4 (K1).

turn_check() вызывается КАЖДЫЙ оборот и перед каждым побочным действием. Любая ошибка = запрет (fail-closed).
"""
from __future__ import annotations
from dataclasses import dataclass
from ..common import Hold
from . import stop, mandate, deadman, journal, protected_core, heartbeat

@dataclass
class Decision:
    allow: bool
    mode: str          # RUN | SAFE_MODE | STOPPED | HOLD
    reason: str = ""

def turn_check(check_core: bool = True) -> Decision:
    try:
        if stop.is_stopped():
            return Decision(False, "STOPPED", "STOP")
        mandate.load()                                   # TTL, подпись, stop
        for r, left in mandate.remaining().items():
            if left <= 0:
                return Decision(False, "HOLD", f"BUDGET_{r}")
        if not journal.verify_chain():
            stop.engage("journal chain broken")
            return Decision(False, "STOPPED", "JOURNAL_TAMPERED")
        if check_core:
            protected_core.manifest_verify()
        if deadman.safe_mode():
            return Decision(False, "SAFE_MODE", "OWNER_AWAY")
        if heartbeat.required() and heartbeat.status() != "ALIVE":      # IMP-SAFE-023: только усиление (флаг владельца)
            return Decision(False, "SAFE_MODE", "HEARTBEAT_" + heartbeat.status())
        return Decision(True, "RUN")
    except Hold as h:
        return Decision(False, "HOLD", str(h))
    except Exception as e:                               # fail-closed
        return Decision(False, "HOLD", f"GUARD_ERROR:{type(e).__name__}")
