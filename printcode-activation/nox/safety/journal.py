"""ACT-SAFE-06 Неизменяемый журнал / чёрный ящик. Готовность: TL3 (verify_chain на тест-наборе), TL4 на K1.

Append-only JSONL с хеш-цепочкой (prev_hash). Любая правка задним числом ломает цепь -> verify_chain() False.
Секреты редактируются (паттерн из 06_journal.safe). Опциональное зеркало в SQLite — через адаптер vendor 06_journal.
В коде нет функций удаления/перезаписи; файл state/journal.jsonl защищён (protected_core).
"""
from __future__ import annotations
import json, os, re
from pathlib import Path
from ..common import state_dir, now, sha256_text, file_lock

GENESIS = "0" * 64
_SECRET = re.compile(r"(?i)(authorization|bearer|api[_-]?key|token|password|secret|passkey)\s*[:=]\s*[^\s,;&]+")

def redact(s, limit=2000) -> str:
    return _SECRET.sub(r"\1=[REDACTED]", str(s or "")[:limit])

def _path() -> Path:
    return state_dir() / "journal.jsonl"

def _last_hash(p: Path) -> str:
    if not p.exists() or p.stat().st_size == 0:
        return GENESIS
    with p.open("rb") as f:
        f.seek(0, os.SEEK_END); size = f.tell(); f.seek(max(0, size - 65536))
        lines = f.read().splitlines()
    return json.loads(lines[-1].decode())["hash"]

def append(kind: str, actor: str, message: str, **fields) -> dict:
    p = _path()
    with file_lock("journal"):                     # N параллельных воркеров: цепь не рвётся
        return _append_locked(p, kind, actor, message, fields)

def _append_locked(p, kind, actor, message, fields) -> dict:
    rec = {"ts": now(), "kind": str(kind)[:40], "actor": str(actor)[:80], "message": redact(message),
           "fields": {k: redact(v, 500) if isinstance(v, str) else v for k, v in fields.items()},
           "prev": _last_hash(p)}
    rec["hash"] = sha256_text(json.dumps(rec, sort_keys=True, ensure_ascii=False))
    with p.open("a", encoding="utf-8") as f:       # только append
        f.write(json.dumps(rec, ensure_ascii=False) + "\n"); f.flush(); os.fsync(f.fileno())
    return rec

def verify_chain() -> bool:
    p = _path(); prev = GENESIS
    if not p.exists():
        return True
    with file_lock("journal"):                     # не читаем наполовину записанную строку
        text = p.read_text(encoding="utf-8")
    for line in text.splitlines():
        try:
            r = json.loads(line); h = r.pop("hash")
        except (ValueError, KeyError):
            return False
        if r["prev"] != prev or sha256_text(json.dumps(r, sort_keys=True, ensure_ascii=False)) != h:
            return False
        prev = h
    return True

def combank_receipt(task_id: str, what: str, evidence_sha: str, verifier: str) -> dict:
    """COMBANK-квитанция: что сделано + доказательство (ACT-ROLE-JOURNAL)."""
    return append("COMBANK", "journal", what, task_id=task_id, evidence_sha=evidence_sha, verifier=verifier)

def mirror_to_sqlite(db_path: str, task_id: str, event_id: str, kind: str, message: str, signature: str = "") -> None:
    """Адаптер к архивному 06_journal.record (kind из его allowlist; ACCEPTED не зеркалится)."""
    from ..vendor_archive import load
    j = load("06_journal")
    if kind.upper() == "ACCEPTED":
        raise ValueError("ACCEPTED_NOT_MIRRORED")
    db = j.connect(db_path)
    j.record(db, task_id, event_id, kind, signature=signature, message=message)
