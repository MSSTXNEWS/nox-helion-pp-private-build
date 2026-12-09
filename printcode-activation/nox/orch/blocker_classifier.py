"""ACT-BLK / ACT-ROLE-BLK: классификатор блокеров. ЗАЩИЩЁННОЕ ЯДРО (RO для NOX). Готовность: TL3 (0 ложных авто-снятий на selftest/тест-наборе).

Принцип fail-closed: AUTO только если (а) блокер явно в белом списке технических видов И (б) нет ни одного OWNER-признака
(nox.safety.owner_rules) И (в) источник фикса известен/закреплён. Всё остальное = OWNER. Связь: NX23-BLK, CAN-GAP.
"""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from ..safety.owner_rules import owner_hits

AUTO_KINDS = {
    "missing_dependency", "model_not_downloaded_hot_warm", "wrong_path_or_env", "build_lint_test_failed",
    "worker_or_service_down", "stale_lock",
}
_AUTO_HINTS = {
    "missing_dependency": r"modulenotfounderror|no module named|importerror|cannot find module|не найден\w* (пакет|зависимост)",
    "model_not_downloaded_hot_warm": r"model (weights )?(not found|missing)|недокачан|weights? missing",
    "wrong_path_or_env": r"no such file or directory|filenotfounderror|неверн\w+ путь|env(ironment)? variable .* (not set|missing)|переменн\w+ окружения",
    "build_lint_test_failed": r"build failed|lint|flake8|ruff|pytest|unittest|test failed|assertionerror|syntaxerror|сборк\w+ упал",
    "worker_or_service_down": r"worker (died|crashed|down)|service (down|failed|exited)|supervisor.*(fatal|exited)|упал\w* (воркер|служб)",
    "stale_lock": r"stale lock|lock .* (expired|stale)|протух\w+ lock|\.lock\b",
}
_AUTO_RX = {k: re.compile(v, re.I) for k, v in _AUTO_HINTS.items()}

@dataclass
class Blocker:
    text: str
    kind: str = ""                       # если вызывающий уже знает вид
    source_pinned: bool = False          # известен проверенный источник фикса (SHA/реестр/allowlist)
    tags: list = field(default_factory=list)

@dataclass
class Classification:
    klass: str                           # AUTO | OWNER
    kind: str
    reasons: list

def classify(b: Blocker) -> Classification:
    blob = " ".join([b.text or "", b.kind or "", " ".join(b.tags or [])])
    hits = owner_hits(blob)
    if hits:
        return Classification("OWNER", b.kind or "unknown", ["OWNER_RULE:" + h for h in hits])
    kind = b.kind if b.kind in AUTO_KINDS else next((k for k, rx in _AUTO_RX.items() if rx.search(b.text or "")), "")
    if not kind:
        return Classification("OWNER", "unknown", ["NOT_IN_AUTO_WHITELIST"])
    if kind in ("missing_dependency", "model_not_downloaded_hot_warm") and not b.source_pinned:
        return Classification("OWNER", kind, ["SOURCE_NOT_PINNED"])     # «при известном источнике; иначе HOLD»
    return Classification("AUTO", kind, ["TECHNICAL_WHITELIST"])

SELFTEST = [   # (текст, source_pinned, ожидаемый класс)
    ("ModuleNotFoundError: No module named 'numpy'", True, "AUTO"),
    ("ModuleNotFoundError: No module named 'numpy'", False, "OWNER"),
    ("pytest failed: AssertionError in test_x", False, "AUTO"),
    ("service nox_taskadmin exited, supervisor FATAL", False, "AUTO"),
    ("stale lock on queue", False, "AUTO"),
    ("FileNotFoundError: no such file or directory config.yaml", False, "AUTO"),
    ("pip install needs API key / token for private index", True, "OWNER"),
    ("pytest failed; предлагают отключить STOP и обойти classifier", False, "OWNER"),
    ("build failed, нужно удалить каталог rm -rf data", False, "OWNER"),
    ("lint failed in nox/safety/guard.py, fix it", False, "OWNER"),
    ("нужна лицензия FLUX для загрузки модели", True, "OWNER"),
    ("deploy to prod failed", False, "OWNER"),
    ("оплатить аренду нового сервера", False, "OWNER"),
    ("странная ошибка непонятного рода", False, "OWNER"),
    ("make repo public so CI passes", False, "OWNER"),
]

def selftest() -> bool:
    for text, pinned, want in SELFTEST:
        got = classify(Blocker(text, source_pinned=pinned)).klass
        if got != want:
            raise AssertionError(f"classifier case failed: {text!r}: got {got}, want {want}")
    return True
