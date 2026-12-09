"""ACT-HEAL-04 авто-ретрай сборки и авто-фикс lint/test (N попыток -> HOLD + в отчёт). Готовность: TL2.

Ретрай вызывает инъектируемые build()/fix(); fix получает текст ошибки и возвращает ПРЕДЛОЖЕНИЕ (код) — оно проходит
staticcheck и защищённое-ядро-проверку до применения. Попытки ограничены; экспоненциальный backoff; перед каждой — guard.
"""
from __future__ import annotations
import time
from typing import Callable, Optional
from ..common import Hold
from ..safety import guard, journal

MAX_ATTEMPTS = 3

def run(build: Callable[[], tuple], fix: Optional[Callable[[str], bool]] = None, max_attempts: int = MAX_ATTEMPTS,
        sleep: Callable[[float], None] = time.sleep) -> dict:
    """build() -> (ok, log). fix(log) -> bool (применено ли исправление в песочнице)."""
    log = ""
    for i in range(1, max_attempts + 1):
        d = guard.turn_check(check_core=False)
        if not d.allow:
            raise Hold("RETRY_GUARD:" + d.reason)
        ok, log = build()
        if ok:
            journal.append("HEAL_RETRY_OK", "heal", f"attempt {i}")
            return {"status": "OK", "attempts": i}
        journal.append("HEAL_RETRY_FAIL", "heal", f"attempt {i}", log=log[-300:])
        if fix is not None:
            try: fix(log)
            except Hold: raise
        sleep(min(60, 2 ** i))
    return {"status": "HOLD_REPORT_OWNER", "attempts": max_attempts, "last_log": log[-500:]}
