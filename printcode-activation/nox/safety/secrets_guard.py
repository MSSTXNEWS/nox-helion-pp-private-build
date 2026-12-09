"""ACT-SAFE-11 Секреты никогда в код/логи/репо. Готовность: TL3.

scan(text) находит похожее на секрет; assert_clean() — Hold. В код пишутся только ИМЕНА env/пути.
"""
from __future__ import annotations
import re
from ..common import Hold

PATTERNS = {
    "private_key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "aws_key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "github_token": re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b"),
    "hf_token": re.compile(r"\bhf_[A-Za-z0-9]{30,}\b"),
    "slack_token": re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b"),
    "generic_assign": re.compile(r"(?i)\b(api[_-]?key|secret|token|passw(?:or)?d|passkey)\b\s*[:=]\s*['\"][^'\"\s]{12,}['\"]"),
    "bearer": re.compile(r"(?i)bearer\s+[A-Za-z0-9._\-]{20,}"),
}

def scan(text: str) -> list:
    return [n for n, rx in PATTERNS.items() if rx.search(text or "")]

def assert_clean(text: str, where: str = "") -> None:
    hits = scan(text)
    if hits:
        raise Hold(f"SECRET_IN_CONTENT:{where}:{','.join(hits)}")
