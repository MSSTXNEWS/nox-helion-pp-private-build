"""CAN-BLK-022 COMPACTION_LOSS: жёсткие ограничения не теряются при compact/expand. Готовность: TL2 (K1: прогон на живой памяти S03).

Жёсткое ограничение = строка с маркером (ЖЁСТКО:, НЕЛЬЗЯ, MUST:, NEVER:, FORBIDDEN:, HARD:). compact(text, budget_chars) всегда сохраняет ВСЕ такие строки
дословно, остальное сжимает с хвоста; если сами ограничения не влезают в бюджет — Hold (усечь молча нельзя). verify_preserved(before, after) —
проверка «ничего не потеряно» (используется после consolidate/replay).
"""
from __future__ import annotations
import re
from ..common import Hold

_HARD = re.compile(r"(?im)^\s*[-*]?\s*(ЖЁСТКО|ЖЕСТКО|НЕЛЬЗЯ|MUST|NEVER|FORBIDDEN|HARD)\b.*$")

def hard_lines(text: str) -> list:
    return [m.group(0).strip() for m in _HARD.finditer(text or "")]

def compact(text: str, budget_chars: int) -> str:
    pinned = hard_lines(text)
    pin_len = sum(len(x) + 1 for x in pinned)
    if pin_len > budget_chars: raise Hold("CONSTRAINTS_EXCEED_BUDGET")
    rest = [ln for ln in (text or "").splitlines() if ln.strip() not in pinned]
    out, used = [], pin_len
    for ln in rest:
        if used + len(ln) + 1 > budget_chars: break
        out.append(ln); used += len(ln) + 1
    return "\n".join(pinned + out)

def verify_preserved(before: str, after: str) -> list:
    """-> список потерянных жёстких строк (пусто = OK)."""
    have = set(hard_lines(after))
    return [x for x in hard_lines(before) if x not in have]
