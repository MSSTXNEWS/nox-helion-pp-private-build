"""База ролей. Каждая роль — класс с: моделью (имя + тир), входом/выходом (схемы-ключи), приоритетом/гейтом паспорта.

Готовность: TL2 (K1: прогон роли с реальной моделью). Правило ACT-SAFE-05: автор и проверяющий — РАЗНЫЕ роли-экземпляры;
assert_independent() ещё и требует разные model (чтобы «проверка» не была тем же самым ответом).
Роль без бэкенда модели не выдумывает результат: Hold (HOLD_NATIVE_EVIDENCE).
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Callable, Optional
from ..common import Hold, HoldUnknown, sha256_text
from ..models.absorb import ModelPort
from ..safety import journal, secrets_guard

@dataclass
class RoleSpec:
    role_id: str
    title: str
    model: str = "default-warm"
    tier: str = "WARM"
    inputs: tuple = ("task",)
    outputs: tuple = ("result",)
    priority: str = "P1"
    gate: str = "G4"
    author_only: bool = False        # True: роль производит артефакт (автор); False: может быть проверяющим
    is_verifier: bool = False

@dataclass
class RoleResult:
    role_id: str
    author: str
    output: dict
    evidence_sha: str = ""

@dataclass
class Services:
    """Внедряемые зависимости (всё опционально; отсутствующее -> Hold при обращении)."""
    admin: Any = None
    model: Optional[ModelPort] = None
    memory_long: Any = None
    memory_working: Any = None
    registry: Any = None
    metrics: Any = None
    extra: dict = field(default_factory=dict)
    def need(self, name: str):
        v = getattr(self, name, None)
        if v is None: raise Hold(f"SERVICE_MISSING:{name}")
        return v

REGISTRY: dict = {}

class Role:
    spec: RoleSpec
    def __init__(self, svc: Optional[Services] = None, instance: str = "a"):
        self.svc, self.instance = svc or Services(), instance
    @property
    def author_id(self) -> str:
        return f"{self.spec.role_id}#{self.instance}"
    def ask(self, prompt: str, **kw) -> str:
        secrets_guard.assert_clean(prompt, "role.prompt")
        return self.svc.need("model").call(self.spec.model, prompt, **kw)
    def perform(self, task: dict, ctx: dict) -> dict:
        """Переопределяется. По умолчанию: вызов модели с карточкой роли (вход -> выход)."""
        missing = [k for k in self.spec.inputs if k not in task]
        if missing: raise Hold(f"ROLE_INPUT_MISSING:{self.spec.role_id}:{missing}")
        text = self.ask(f"[{self.spec.role_id} {self.spec.title}] вход={ {k: task[k] for k in self.spec.inputs} } -> выход={list(self.spec.outputs)}")
        return {self.spec.outputs[0]: text}
    def run(self, task: dict, ctx: Optional[dict] = None) -> RoleResult:
        out = self.perform(task, ctx or {})
        sha = sha256_text(repr(sorted(out.items(), key=lambda x: x[0])))
        journal.append("ROLE_RUN", self.author_id, self.spec.title, evidence_sha=sha)
        return RoleResult(self.spec.role_id, self.author_id, out, sha)

def register(cls):
    REGISTRY[cls.spec.role_id] = cls
    return cls

def get(role_id: str, svc: Optional[Services] = None, instance: str = "a") -> Role:
    if role_id not in REGISTRY: raise HoldUnknown("ROLE_UNKNOWN:" + role_id)
    return REGISTRY[role_id](svc, instance)

def assert_independent(author: Role, verifier: Role) -> None:
    if author.author_id == verifier.author_id or author.spec.role_id == verifier.spec.role_id:
        raise Hold("AUTHOR_EQ_VERIFIER")
    if author.spec.model == verifier.spec.model and author.spec.model != "none":
        raise Hold("AUTHOR_VERIFIER_SAME_MODEL")
