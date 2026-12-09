"""CAN-BLK-045 CONTEXT_WINDOWS: бюджет контекста на слот (вход + резерв выхода) БЕЗ молчаливого усечения. Готовность: TL2 (K1: реальные окна KV моделей).

fit(prompt_tokens, window, out_reserve) -> число токенов, доступных выходу; если вход + резерв не помещается — Hold CONTEXT_OVERFLOW
(вызывающий обязан разбить задачу/сжать ЯВНО, а не обрезать молча). estimate_tokens() — консервативная оценка (len/3 для кириллицы/кода: завышает).
Окно берётся из конфига владельца (models[].context_tokens); неизвестное окно = HoldUnknown (не подставляем «обычное»).
"""
from __future__ import annotations
from typing import Optional
from ..common import Hold, HoldUnknown

def estimate_tokens(text: str) -> int:
    return (len(text) + 2) // 3 + 8

def fit(prompt_tokens: int, window: Optional[int], out_reserve: int = 1024, max_out: Optional[int] = None) -> int:
    if not window or window <= 0: raise HoldUnknown("CONTEXT_WINDOW_UNKNOWN")
    if prompt_tokens + out_reserve > window:
        raise Hold(f"CONTEXT_OVERFLOW:{prompt_tokens}+{out_reserve}>{window}")
    room = window - prompt_tokens
    return min(room, max_out) if max_out else room

def check_prompt(text: str, window: Optional[int], out_reserve: int = 1024) -> int:
    return fit(estimate_tokens(text), window, out_reserve)
