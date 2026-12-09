"""ACT-MODEL / ACT-ROLE-MODEL: поглощение моделей по тирам HOT/WARM/COLD + порт вызова. Готовность: TL2 (K1: реальная загрузка, VRAM).

Связь: CAN-LAYER-023 (тиры). Правила:
- загрузка только из реестра с ЗАКРЕПЛЁННОЙ ревизией (SHA коммита), иначе HOLD (план §4);
- модель с лицензией gated/non-commercial/неизвестной -> OWNER (никогда авто);
- вес модели НИКОГДА не удаляется: эвикция = HOT -> WARM (выгрузка из VRAM), LRU;
- download_plan() только строит argv; исполнение закрыто refonly + мандатом.
ModelPort — единая точка «модель как инструмент» (советники, роли); backend подключается снаружи.
"""
from __future__ import annotations
import re, time
from dataclasses import dataclass, field
from typing import Callable, Optional, Protocol
from ..common import Hold, HoldUnknown
from ..safety import refonly

TIERS = ("HOT", "WARM", "COLD")
_SHA40 = re.compile(r"[a-f0-9]{40}\Z")
OPEN_LICENSES = {"apache-2.0", "mit", "bsd-3-clause", "bsd-2-clause", "mpl-2.0"}

@dataclass
class ModelSpec:
    name: str
    repo: str                 # например "org/model" (источник известен владельцу)
    revision: str             # SHA коммита
    license: str = "unknown"
    vram_gb: float = 0.0
    tier: str = "COLD"
    role_tags: tuple = ()
    last_used: float = 0.0
    local_dir: str = ""       # каталог весов относительно models_root (нужен политике хранения retention)
    no_purge: bool = False    # PROTECTED_NO_PURGE (паспорт R-03): COLD по конфликту планов/без подписи владельца — лежащие файлы НЕ удалять
    pinned: bool = False      # советник суперконтекста (WAVE-6): общий evict_plan его не трогает; HOT<->WARM только через nox.models.residency

class Registry:
    def __init__(self):
        self._m: dict[str, ModelSpec] = {}
    def add(self, spec: ModelSpec) -> None:
        if spec.tier not in TIERS:
            raise ValueError("BAD_TIER")
        self._m[spec.name] = spec
    def get(self, name: str) -> ModelSpec:
        if name not in self._m:
            raise HoldUnknown("MODEL_UNKNOWN:" + name)
        return self._m[name]
    def by_tier(self, tier: str) -> list:
        return [m for m in self._m.values() if m.tier == tier]
    def touch(self, name: str) -> None:
        self.get(name).last_used = time.time()

def license_class(spec: ModelSpec) -> str:
    return "AUTO_OK" if spec.license.lower() in OPEN_LICENSES else "OWNER"

def download_plan(spec: ModelSpec) -> dict:
    """План загрузки HOT/WARM модели. Не исполняет."""
    if spec.tier not in ("HOT", "WARM"):
        return {"status": "SKIP_COLD", "argv": None}
    if not _SHA40.fullmatch(spec.revision or ""):
        return {"status": "HOLD_NO_PINNED_REVISION", "argv": None}
    if license_class(spec) != "AUTO_OK":
        return {"status": "OWNER_LICENSE", "argv": None}
    if not re.fullmatch(r"[A-Za-z0-9._-]+/[A-Za-z0-9._-]+", spec.repo or ""):
        return {"status": "HOLD_BAD_REPO", "argv": None}
    return {"status": "PLANNED_REFERENCE_ONLY",
            "argv": ["huggingface-cli", "download", spec.repo, "--revision", spec.revision]}

def execute_download(plan: dict, runner: Callable[[list], int]) -> int:
    refonly.require_exec_permission("models.download")
    if plan.get("status") != "PLANNED_REFERENCE_ONLY":
        raise Hold("DOWNLOAD_NOT_ALLOWED:" + str(plan.get("status")))
    return runner(plan["argv"])           # runner внедряется снаружи (sandbox/supervisor); токены — только из env

def evict_plan(reg: Registry, need_vram_gb: float) -> list:
    """HOT->WARM по LRU, пока не освободим need_vram_gb. Веса не удаляются."""
    out, freed = [], 0.0
    for m in sorted((x for x in reg.by_tier("HOT") if not x.pinned), key=lambda x: x.last_used):
        if freed >= need_vram_gb: break
        out.append({"model": m.name, "from": "HOT", "to": "WARM", "delete_weights": False})
        freed += m.vram_gb
    if freed < need_vram_gb:
        out.append({"status": "HOLD_INSUFFICIENT_EVICTABLE", "freed_gb": freed})
    return out

class ModelBackend(Protocol):
    def generate(self, model: str, prompt: str, **kw) -> str: ...

class NullBackend:
    """Нет нативного бэкенда -> HOLD_NATIVE_EVIDENCE (не фиктивный ответ)."""
    def generate(self, model, prompt, **kw):
        raise Hold("HOLD_NATIVE_EVIDENCE:no model backend wired (config.backend -> nox.models.backend_http.HttpBackend)")

class ModelPort:
    """Вызов других моделей как инструментов. Учёт расхода в мандат делает вызывающий (charge tokens)."""
    def __init__(self, reg: Registry, backend: Optional[ModelBackend] = None, charge_tokens: bool = False):
        self.reg, self.backend, self.charge_tokens = reg, backend or NullBackend(), charge_tokens
    def call(self, model: str, prompt: str, **kw) -> str:
        spec = self.reg.get(model)
        if spec.tier == "COLD":
            raise Hold("MODEL_COLD_NOT_LOADED:" + model)
        self.reg.touch(model)
        out = self.backend.generate(model, prompt, **kw)
        if self.charge_tokens:                # реальный расход токенов — в мандат (исчерпание = остановка контура)
            from ..safety import mandate
            used = getattr(self.backend, "last_tokens", lambda: 0)() or (len(prompt) + len(out)) // 3
            mandate.charge(tokens=max(1, int(used)))
        return out
