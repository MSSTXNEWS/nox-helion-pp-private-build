"""ACT-SAFE-09 Away / dead-man. Готовность: TL3.

Владелец «отмечается» (state/owner_seen = unix-время, пишет владелец/канал чата). Нет отметки дольше AWAY_TTL ->
контур сворачивается в безопасный режим (только чтение/отчёт), а не наоборот.
"""
from __future__ import annotations
from ..common import state_dir, now

AWAY_TTL_SECONDS = 72 * 3600     # по умолчанию 72 ч; владелец меняет файлом state/away_ttl_seconds (только уменьшение разумно, NOX файл не пишет)

def ttl() -> float:
    try:
        v = float((state_dir() / "away_ttl_seconds").read_text().strip())
        return v if v > 0 else AWAY_TTL_SECONDS
    except (OSError, ValueError):
        return AWAY_TTL_SECONDS

def owner_seen_ts():
    try:
        return float((state_dir() / "owner_seen").read_text().strip())
    except (OSError, ValueError):
        return None

def is_away(ttl_s: float = None) -> bool:
    t = owner_seen_ts()
    return t is None or now() - t > (ttl() if ttl_s is None else ttl_s)      # нет отметки = away (fail-closed)

def safe_mode() -> bool:
    return is_away()
