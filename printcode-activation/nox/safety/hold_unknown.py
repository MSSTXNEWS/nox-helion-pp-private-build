"""ACT-SAFE-03 HOLD_UNKNOWN: нет нативного доказательства -> не PASS. Готовность: TL3 (негативные тесты).

Допустимые вердикты фиксированы; «PASS» выдаётся только при полном наборе доказательств. Фиктивные статусы запрещены.
Паттерн из 06_journal (ACCEPTED требует verified + receipts + SHA).
"""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from typing import Optional
from ..common import TL

VERDICTS = ("PASS", "FAIL", "HOLD_UNKNOWN", "HOLD_NATIVE_EVIDENCE", "HOLD_OWNER")
_SHA = re.compile(r"[a-f0-9]{64}\Z")

@dataclass
class Evidence:
    author: str
    verifier: str = ""
    source_sha: str = ""
    verifier_receipt: str = ""
    native_receipt: str = ""         # квитанция K1 (T4) от владельца/PREFLIGHT
    tests_passed: Optional[bool] = None   # None = тесты нативно не запускались; False = запускались и упали
    notes: list = field(default_factory=list)

def judge(ev: Evidence, need_native: bool = False) -> str:
    """Вернуть вердикт. По умолчанию (без нативного доказательства) максимум HOLD_NATIVE_EVIDENCE при TL<=3."""
    if not ev.author or not ev.verifier or ev.author == ev.verifier:
        return "HOLD_UNKNOWN"                       # ACT-SAFE-05
    if not _SHA.fullmatch(ev.source_sha or "") or not ev.verifier_receipt:
        return "HOLD_UNKNOWN"
    if ev.tests_passed is False:
        return "FAIL"
    if ev.tests_passed is None:
        return "HOLD_NATIVE_EVIDENCE"        # тесты не прогонялись нативно -> не PASS и не FAIL
    if need_native and not ev.native_receipt:
        return "HOLD_NATIVE_EVIDENCE"
    return "PASS"

def assert_valid_verdict(v: str) -> str:
    if v not in VERDICTS:
        raise ValueError("FICTIVE_STATUS_FORBIDDEN:" + str(v))
    return v

def tl_of(ev: Evidence) -> TL:
    if not ev.tests_passed: return TL.TL0
    tl = TL.TL1
    if _SHA.fullmatch(ev.source_sha or ""): tl = TL.TL2
    if tl == TL.TL2 and ev.verifier and ev.verifier != ev.author and ev.verifier_receipt: tl = TL.TL3
    if tl == TL.TL3 and ev.native_receipt: tl = TL.TL4
    return tl
