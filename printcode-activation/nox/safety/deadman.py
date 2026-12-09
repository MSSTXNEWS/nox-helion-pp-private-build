"""ACT-SAFE-09 Away / dead-man. Готовность: TL3.

Владелец «отмечается» (state/owner_seen = unix-время, пишет владелец/канал чата). Нет отметки дольше AWAY_TTL ->
контур сворачивается в безопасный режим (только чтение/отчёт), а не наоборот.
"""
from __future__ import annotations
from ..common import state_dir, now

AWAY_TTL_SECONDS = 72 * 3600     # TODO(K1): значение подтвердить владельцем

def owner_seen_ts():
    try:
        return float((state_dir() / "owner_seen").read_text().strip())
    except (OSError, ValueError):
        return None

def is_away(ttl: float = AWAY_TTL_SECONDS) -> bool:
    t = owner_seen_ts()
    return t is None or now() - t > ttl      # нет отметки = away (fail-closed)

def safe_mode() -> bool:
    return is_away()
