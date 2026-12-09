"""CAN-RULE-032 / CAN-BLK-022: compaction без потерь жёстких ограничений. Готовность: TL1 (клон).

Якоря = то, что терять нельзя: ID (XXX-NNN), SHA-256/хеши, числа с единицами, даты, слова-запреты (НЕ/нельзя/запрещено/never/must not) и строки, помеченные PIN:.
compact() принимает summarize-функцию (в проде — модель; не исполняется здесь) и ПРОВЕРЯЕТ результат: потерян якорь -> Hold, исходник не заменяется.
"""
from __future__ import annotations
import re
from typing import Callable
from ..common import Hold

_ANCHORS = [re.compile(p) for p in (r"\b[A-Z]{2,}(?:-[A-Z0-9]+)*-\d{1,4}\b", r"\b[0-9a-f]{40,64}\b", r"\b\d{4}-\d{2}-\d{2}\b",
                                     r"(?i)\b(?:не|нельзя|запрещ\w+|never|must not|forbidden)\b[^.\n]{0,60}")]


def anchors(text: str) -> set:
    out = set()
    for rx in _ANCHORS: out |= {m.group(0).strip() for m in rx.finditer(text or "")}
    out |= {l[4:].strip() for l in (text or "").splitlines() if l.startswith("PIN:")}
    return out


def lost_anchors(original: str, compacted: str) -> list:
    return sorted(a for a in anchors(original) if a not in (compacted or ""))


def compact(original: str, summarize: Callable[[str], str]) -> str:
    c = summarize(original)
    lost = lost_anchors(original, c)
    if lost: raise Hold("COMPACTION_LOSS:" + "|".join(lost[:5]))
    return c
