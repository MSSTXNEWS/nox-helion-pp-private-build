"""ACT-SAFE-12 / HOLD_NATIVE_EVIDENCE: гейт побочных эффектов.

Готовность: TL4 (проверить на K1, что без флага ни один эффект не проходит).
По умолчанию КОД REFERENCE-ONLY: любые процессы/сеть/установки запрещены, пока владелец
не создаст файл state/EXEC_ENABLED_BY_OWNER (содержит sha256 мандата). Сам NOX файл не создаёт и не меняет.
"""
from __future__ import annotations
from ..common import Hold, state_dir, read_json

FLAG = "EXEC_ENABLED_BY_OWNER"


def exec_enabled() -> bool:
    return (state_dir() / FLAG).is_file()


def require_exec_permission(what: str) -> None:
    if not exec_enabled():
        raise Hold(f"HOLD_NATIVE_EVIDENCE: побочный эффект '{what}' запрещён в reference-only режиме")
