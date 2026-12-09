"""IMP-CONS-007/008/009: панель судей (PoLL), верификация судьи против известных ответов, анти-смещение. Готовность: TL1 (клон).

- Панель из >=3 РАЗНЫХ семейств моделей (PoLL); судья того же семейства, что автор любого из кандидатов, исключается (self-preference).
- Судья допускается только после calibrate(): точность на эталонных парах >= порога; некалиброванный/провалившийся судья не голосует (fail-closed).
- Позиционное смещение: каждая пара оценивается в обоих порядках; несогласованный вердикт судьи = ничья.
- Смещение длины: если победитель длиннее в >length_ratio раз и отрыв голосов минимален — флаг length_bias (не молчаливое принятие).
Нет кворума допущенных судей -> HOLD_UNKNOWN. Реальные модели-судьи подключаются через инъектируемый fn (K1/бэкенд).
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Callable, Optional

JudgeFn = Callable[[str, str, str], str]      # (task, first, second) -> "A"|"B"|"TIE"
MIN_PANEL = 3


@dataclass
class Judge:
    name: str
    family: str
    fn: JudgeFn
    accuracy: Optional[float] = None
    calibrated: bool = False


def _swap(v: str) -> str:
    return {"A": "B", "B": "A"}.get(v, "TIE")


def verify_judge(judge: Judge, golden: list, threshold: float = 0.8, min_cases: int = 4) -> float:
    """golden: [(task, a, b, expected 'A'|'B')]. Оценка в обоих порядках; точность считается по согласованным верным вердиктам."""
    if len(golden) < min_cases:
        judge.calibrated = False; judge.accuracy = None; return 0.0
    ok = 0
    for task, a, b, exp in golden:
        try:
            v1 = judge.fn(task, a, b); v2 = _swap(judge.fn(task, b, a))
        except Exception:
            continue
        if v1 == v2 == exp: ok += 1
    judge.accuracy = ok / len(golden); judge.calibrated = judge.accuracy >= threshold
    return judge.accuracy


@dataclass
class PanelVerdict:
    status: str                       # WINNER | TIE | HOLD_UNKNOWN
    winner: str = ""                  # "A"|"B"
    votes: dict = field(default_factory=lambda: {"A": 0, "B": 0, "TIE": 0})
    judges_used: list = field(default_factory=list)
    excluded: dict = field(default_factory=dict)
    flags: list = field(default_factory=list)


class Panel:
    def __init__(self, judges: list, length_ratio: float = 1.8):
        self.judges, self.length_ratio = judges, length_ratio
    def calibrate(self, golden: list, threshold: float = 0.8) -> dict:
        return {j.name: verify_judge(j, golden, threshold) for j in self.judges}
    def judge_pair(self, task: str, a: str, b: str, author_families=()) -> PanelVerdict:
        pv = PanelVerdict("HOLD_UNKNOWN"); fams = set(author_families)
        usable = []
        for j in self.judges:
            if not j.calibrated: pv.excluded[j.name] = "NOT_CALIBRATED"
            elif j.family in fams: pv.excluded[j.name] = "SELF_PREFERENCE_FAMILY"
            else: usable.append(j)
        if len({j.family for j in usable}) < MIN_PANEL:
            pv.flags.append("PANEL_BELOW_MIN"); return pv
        for j in usable:
            try:
                v1 = j.fn(task, a, b); v2 = _swap(j.fn(task, b, a))
            except Exception:
                pv.excluded[j.name] = "ERROR"; continue
            v = v1 if v1 == v2 and v1 in ("A", "B") else "TIE"
            if v == "TIE" and v1 != v2: pv.flags.append("POSITION_BIAS:" + j.name)
            pv.votes[v] += 1; pv.judges_used.append(j.name)
        if len(pv.judges_used) < MIN_PANEL:
            pv.flags.append("PANEL_BELOW_MIN"); return pv
        pa, pb = pv.votes["A"], pv.votes["B"]
        if pa == pb: pv.status = "TIE"; return pv
        pv.winner = "A" if pa > pb else "B"; pv.status = "WINNER"
        w, l = (a, b) if pv.winner == "A" else (b, a)
        if len(w) > self.length_ratio * max(1, len(l)) and abs(pa - pb) <= 1:
            pv.flags.append("LENGTH_BIAS_SUSPECT")
        return pv
