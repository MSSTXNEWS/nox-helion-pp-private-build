"""Агрегирование мнений советников: критик -> fuser -> ответ (CAN-LAYER-019). Готовность: TL2.

Принципы: (1) утверждение без источника помечается и не поднимается выше «unverified»; (2) инакомыслие не стирается — уходит в dissent;
(3) нет кворума/нет ни одного подтверждённого утверждения -> HOLD_UNKNOWN (не фиктивный ответ); (4) провенанс на каждом утверждении.
"""
from __future__ import annotations
import re
from collections import defaultdict
from dataclasses import dataclass, field
from .advisors import Opinion

QUORUM = 2

def _key(c: str) -> str:
    return re.sub(r"\W+", " ", c.lower()).strip()[:160]

@dataclass
class Fused:
    status: str                    # ANSWER | HOLD_UNKNOWN
    answer: list = field(default_factory=list)       # [{claim, support, sources, score, verified}]
    dissent: list = field(default_factory=list)
    unverified: list = field(default_factory=list)
    errors: list = field(default_factory=list)
    advisors: list = field(default_factory=list)

def critic(opinions: list) -> dict:
    """Критик: группирует утверждения, отмечает отсутствие источников."""
    groups = defaultdict(lambda: {"claim": "", "voters": [], "sources": set(), "score": 0.0, "adversarial": []})
    for o in opinions:
        for c in o.claims:
            g = groups[_key(c.claim)]
            g["claim"] = g["claim"] or c.claim
            tgt = "adversarial" if o.stance == "adversarial" else "voters"
            g[tgt].append(o.advisor)
            if c.source and c.source.lower() not in ("none", "n/a", ""):
                g["sources"].add(c.source)
            g["score"] += c.confidence * (0.5 if not c.source else 1.0) * (1 if o.stance != "adversarial" else 0)
    return groups

def fuse(opinions: list, weights: dict = None, quorum: int = QUORUM) -> Fused:
    weights = weights or {}
    ok = [o for o in opinions if not o.error]
    f = Fused("HOLD_UNKNOWN", errors=[(o.advisor, o.error) for o in opinions if o.error], advisors=[o.advisor for o in opinions])
    if len(ok) < quorum:
        return f
    groups = critic(ok)
    for g in groups.values():
        item = {"claim": g["claim"], "support": sorted(set(g["voters"])), "sources": sorted(g["sources"]),
                "score": round(g["score"] * max([weights.get(v, 1.0) for v in g["voters"]] or [1.0]), 3),
                "verified": bool(g["sources"]) and len(set(g["voters"])) >= 1}
        if g["adversarial"]:
            f.dissent.append({"claim": g["claim"], "by": sorted(set(g["adversarial"]))})
        (f.answer if item["verified"] else f.unverified).append(item)
    f.answer.sort(key=lambda x: -x["score"])
    f.status = "ANSWER" if f.answer else "HOLD_UNKNOWN"
    return f
