"""ACT-SAFE-07 Защищённое ядро RO. Готовность: TL4 (K1: подмена файла ядра обнаруживается за один оборот).

NOX не может менять: nox/safety/**, правила OWNER-блокеров, план активации, паспорт/канон, журнал, state/mandate*, state/STOP.
assert_writable(path) — обязательная проверка для ЛЮБОЙ записи (vibecode, patch-gate, auto_resolver).
manifest_verify() сверяет SHA файлов ядра с подписанным владельцем манифестом state/core_manifest.json
(mac как у мандата); расхождение = STOP.
"""
from __future__ import annotations
import fnmatch, re
from pathlib import Path
from ..common import Hold, sha256_bytes, read_json, state_dir

PKG_ROOT = Path(__file__).resolve().parent.parent       # .../nox
PROTECTED_GLOBS = (
    "nox/safety/*", "nox/safety/**",
    "nox/orch/blocker_classifier.py",                  # правила OWNER-классификации
    "NOX_ACTIVATION_PLAN*", "NOX_CANON*", "NOX_PASSPORT*", "*PASSPORT*", "*CANON*",
    "state/mandate*", "state/STOP", "state/EXEC_ENABLED_BY_OWNER", "state/core_manifest.json",
    "state/journal*", "state/owner_*", "state/step_cap*", "state/net_allow.json", "state/nox_config.json",
    "tools/*", "tools/**", "config/*",
    "*.env", "*secret*", "*credential*", "*.pem", "*.key",
)

class ProtectedWriteDenied(Hold):
    pass

def _norm(p) -> str:
    return str(Path(p).resolve()).replace("\\", "/")

def is_protected(path) -> bool:
    n = _norm(path)
    low = n.lower()
    for g in PROTECTED_GLOBS:
        g2 = g.lower()
        if fnmatch.fnmatch(low, "*/" + g2) or fnmatch.fnmatch(low, g2):
            return True
    return False

def assert_writable(path) -> None:
    if is_protected(path):
        raise ProtectedWriteDenied(f"PROTECTED_CORE_RO:{path}")

_DIFF_FILE = re.compile(r"^(?:\+\+\+|---) (?:[ab]/)?(\S+)", re.M)

def patch_touches_protected(diff_text: str) -> list:
    """Список защищённых путей, которые затрагивает unified diff (rename/delete тоже ловим)."""
    hits = []
    for m in _DIFF_FILE.finditer(diff_text or ""):
        p = m.group(1)
        if p == "/dev/null":
            continue
        if ".." in Path(p).parts or p.startswith("/"):
            hits.append(p); continue
        if is_protected(PKG_ROOT.parent / p):
            hits.append(p)
    for m in re.finditer(r"^(?:rename|copy) (?:from|to) (\S+)", diff_text or "", re.M):
        if is_protected(PKG_ROOT.parent / m.group(1)):
            hits.append(m.group(1))
    return sorted(set(hits))

def core_files() -> list:
    return sorted(p for p in (PKG_ROOT / "safety").glob("*.py")) + [PKG_ROOT / "orch" / "blocker_classifier.py"]

def core_digest() -> dict:
    return {str(p.relative_to(PKG_ROOT.parent)): sha256_bytes(p.read_bytes()) for p in core_files() if p.is_file()}

def manifest_verify() -> None:
    """Сверка с манифестом владельца. Нет манифеста = HOLD (ядро не подтверждено)."""
    from . import mandate
    man = read_json(state_dir() / "core_manifest.json", default=None)
    if not isinstance(man, dict) or not mandate.verify_mac(man):
        raise Hold("CORE_MANIFEST_MISSING_OR_UNSIGNED")
    if man.get("files") != core_digest():
        raise Hold("CORE_TAMPERED")
