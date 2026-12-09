"""IMP-CONS-001 + CAN-LOOP-016: self-consistency для проверяемых задач. Готовность: TL1 (клон).

N независимых выборок -> нормализация -> голосование. Если задан verify(answer)->bool/None, голосуют ТОЛЬКО подтверждённые ответы
(None = не проверено, не считается). Нет достаточного согласия или нет подтверждённых -> HOLD_UNKNOWN, не «самый частый» наугад.
"""
from __future__ import annotations
from collections import Counter
from dataclasses import dataclass, field
from typing import Callable, Optional


@dataclass
class SCResult:
    status: str                    # ANSWER | HOLD_UNKNOWN
    answer: object = None
    agreement: float = 0.0         # доля голосов победителя среди валидных
    votes: dict = field(default_factory=dict)
    samples: int = 0
    errors: int = 0
    reason: str = ""


def self_consistent(sample_fn: Callable[[int], object], n: int = 5, normalize: Callable = lambda x: x,
                    verify: Optional[Callable[[object], Optional[bool]]] = None, min_agreement: float = 0.5, min_valid: int = 2) -> SCResult:
    if n < 1: raise ValueError("n>=1")
    votes: Counter = Counter(); raw: dict = {}; err = 0
    for i in range(n):
        try: a = sample_fn(i)
        except Exception: err += 1; continue
        if a is None: err += 1; continue
        key = normalize(a)
        if verify is not None and verify(a) is not True: continue
        votes[key] += 1; raw.setdefault(key, a)
    valid = sum(votes.values())
    res = SCResult("HOLD_UNKNOWN", votes=dict(votes), samples=n, errors=err)
    if valid < min_valid:
        res.reason = "NOT_ENOUGH_VALID_SAMPLES"; return res
    key, cnt = sorted(votes.items(), key=lambda kv: (-kv[1], str(kv[0])))[0]
    ties = [k for k, c in votes.items() if c == cnt]
    res.agreement = cnt / valid
    if len(ties) > 1: res.reason = "TIE"; return res
    if res.agreement < min_agreement: res.reason = "LOW_AGREEMENT"; return res
    res.status, res.answer = "ANSWER", raw[key]
    return res
