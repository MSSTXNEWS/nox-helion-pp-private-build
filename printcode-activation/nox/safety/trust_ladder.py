"""ACT-SAFE-04 Лестница TL0..TL8: пороги интеграции/prod. Готовность: TL3.

Порог интеграции в основную ветку (S03) = TL4 (нужно нативное доказательство). Prod = TL5 (канарейка владельца).
Система САМА выше TL3 не поднимает ничего.
"""
from __future__ import annotations
from ..common import TL, MAX_AUTONOMOUS_TL, Hold

INTEGRATE_MIN = TL.TL4
PROD_MIN = TL.TL5

def may_integrate_sandbox(tl: TL) -> bool:
    """Слияние в sandbox-ветку (не main) — достаточно TL3."""
    return tl >= TL.TL3

def may_integrate_main(tl: TL) -> bool:
    return tl >= INTEGRATE_MIN

def may_prod(tl: TL, canary_owner_ok: bool) -> bool:
    return tl >= PROD_MIN and canary_owner_ok is True

def clamp_autonomous(tl: TL) -> TL:
    return TL(min(int(tl), int(MAX_AUTONOMOUS_TL)))

def require(tl: TL, need: TL, what: str) -> None:
    if tl < need:
        raise Hold(f"TL_TOO_LOW:{what}:{int(tl)}<{int(need)}")
