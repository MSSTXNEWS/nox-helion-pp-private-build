"""Советники консилиума (ROLE-007 эксперт A, ROLE-008 контраргументатор B, ROLE-006 фактчекер, ROLE-005 разведчик, ROLE-009 судья).
Готовность: TL2 (K1: живые модели). Каждый советник = разная модель (независимость) + своя позиция (stance).
Советник возвращает JSON {"claims":[{"claim","source","confidence"}],"summary"}; нераспознанный ответ = один claim без источника (будет помечен критиком).
"""
from __future__ import annotations
import json, re
from dataclasses import dataclass, field
from ..common import Hold
from ..models.absorb import ModelPort
from ..safety import secrets_guard

@dataclass
class Claim:
    claim: str
    source: str = ""
    confidence: float = 0.5

@dataclass
class Opinion:
    advisor: str
    role_id: str
    stance: str
    claims: list = field(default_factory=list)
    summary: str = ""
    error: str = ""

@dataclass
class Advisor:
    name: str
    role_id: str
    model: str
    stance: str                # support | adversarial | fact | scout
    weight: float = 1.0
    def prompt(self, q: str) -> str:
        sty = {"support": "Дай лучший обоснованный ответ.", "adversarial": "Найди слабые места и контраргументы к очевидному ответу.",
               "fact": "Проверь фактические утверждения; для каждого укажи источник.", "scout": "Найди проверяемые источники по вопросу."}[self.stance]
        return (f"Ты советник {self.name} ({self.role_id}). {sty}\nВопрос: {q}\n"
                'Ответ строго JSON: {"claims":[{"claim":"...","source":"url|doc|none","confidence":0..1}],"summary":"..."}')
    def opine(self, q: str, port: ModelPort) -> Opinion:
        try:
            raw = port.call(self.model, self.prompt(q))
        except Hold as h:
            return Opinion(self.name, self.role_id, self.stance, error=str(h))
        try:
            secrets_guard.assert_clean(raw, "advisor.out")
        except Hold as h:
            return Opinion(self.name, self.role_id, self.stance, error=str(h))
        m = re.search(r"\{.*\}", raw, re.S)
        try:
            d = json.loads(m.group(0)) if m else {}
            claims = [Claim(str(c.get("claim", ""))[:600], str(c.get("source", ""))[:300], float(c.get("confidence", 0.5)))
                      for c in d.get("claims", []) if c.get("claim")]
            return Opinion(self.name, self.role_id, self.stance, claims, str(d.get("summary", ""))[:1500])
        except (ValueError, TypeError, AttributeError):
            return Opinion(self.name, self.role_id, self.stance, [Claim(raw[:600], "", 0.3)], raw[:300])

DEFAULT_ADVISORS = (
    Advisor("A-эксперт", "ROLE-007", "advisor-a", "support"),
    Advisor("B-контра", "ROLE-008", "advisor-b", "adversarial"),
    Advisor("Фактчекер", "ROLE-006", "auditor", "fact", weight=1.2),
    Advisor("Разведчик", "ROLE-005", "scout", "scout", weight=0.8),
)
JUDGE = Advisor("Судья", "ROLE-009", "judge", "fact", weight=1.5)
