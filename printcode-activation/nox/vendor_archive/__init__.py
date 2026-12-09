"""Адаптер к вендоренному коду архива (CAN-CODE-001..004, 015). Только чтение; SHA в SHA256SUMS.txt.

Файлы архива начинаются с цифры (06_journal.py) -> грузим через importlib по пути и сверяем SHA.
Непроверенное/в ZIP/бинарное сюда НЕ включено (см. HOLD в индексе). nox3_owner.py лежит как справочный:
он импортирует nox3_store, которого в выборке нет -> HOLD_DEPENDENCY, адаптером не используется.
"""
from __future__ import annotations
import hashlib, importlib.util, sys
from pathlib import Path
from ..common import Hold

_DIR = Path(__file__).resolve().parent
_HOLD = {"nox3_owner"}      # зависимость nox3_store отсутствует

def _sums() -> dict:
    out = {}
    for line in (_DIR / "SHA256SUMS.txt").read_text().splitlines():
        h, _, n = line.partition("  ")
        out[n.strip()] = h
    return out

def load(name: str):
    """Загрузить модуль архива по имени (без .py) после проверки SHA256."""
    if name in _HOLD:
        raise Hold("HOLD_DEPENDENCY_MISSING:" + name)
    f = _DIR / f"{name}.py"
    want = _sums().get(f.name)
    if want is None or hashlib.sha256(f.read_bytes()).hexdigest() != want:
        raise Hold("VENDOR_SHA_MISMATCH:" + name)
    mod_name = "nox_vendor_" + name
    if mod_name in sys.modules:
        return sys.modules[mod_name]
    spec = importlib.util.spec_from_file_location(mod_name, f)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod
    spec.loader.exec_module(mod)      # в модулях архива нет побочных эффектов на импорте (проверено ревью)
    return mod
