"""CAN-BLK-009 UNKNOWN_EFFECT + CAN-BLK-043 CURSOR_REPLAY: стабильный ключ идемпотентности и сверка внешнего эффекта. Готовность: TL2 (K1: реальные эффекты).

Эффект (запись в репо/сервис/файл) сначала ЗАЯВЛЯЕТСЯ (intent, ключ = sha256(task_id|revision|kind|target)), потом выполняется
вызывающим, потом ПОДТВЕРЖДАЕТСЯ (commit) с readback-хешем. Если процесс упал между — статус INTENT остаётся, и при повторе
reconcile() сверяет внешнее состояние: совпало -> COMMITTED без повтора; нет -> можно повторить; не удалось прочитать -> UNKNOWN
(HOLD_UNKNOWN: повторять нельзя, решает владелец). Один бизнес-ключ = один эффект: повтор того же ключа не создаёт второй эффект.
Хранилище: state/effects.jsonl (append-only, под file_lock). Сам модуль ничего не исполняет.
"""
from __future__ import annotations
import json
from typing import Callable, Optional
from ..common import Hold, HoldUnknown, state_dir, sha256_text, now, file_lock
from ..safety import journal

def key(task_id: str, revision: str, kind: str, target: str) -> str:
    return sha256_text("|".join((task_id, revision, kind, target)))

def _path():
    return state_dir() / "effects.jsonl"

def _load() -> dict:
    cur: dict = {}
    p = _path()
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            try: r = json.loads(line)
            except ValueError: continue
            cur[r["key"]] = r                                   # последняя запись по ключу
    return cur

def _put(rec: dict) -> None:
    with file_lock("effects"):
        with _path().open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n")

def state(k: str) -> str:
    r = _load().get(k)
    return r["status"] if r else "NONE"

def intend(task_id: str, revision: str, kind: str, target: str, expect_sha: str = "") -> dict:
    """Заявить эффект. Если ключ уже COMMITTED — вернуть его (повторять не нужно); если INTENT/UNKNOWN — вызвать reconcile()."""
    k = key(task_id, revision, kind, target)
    with file_lock("effects_intend"):
        cur = _load().get(k)
        if cur: return cur
        rec = {"key": k, "task_id": task_id, "revision": revision, "kind": kind, "target": target, "expect_sha": expect_sha,
               "status": "INTENT", "ts": now()}
        _put(rec)
    journal.append("EFFECT_INTENT", "effects", kind, key=k, task_id=task_id)
    return rec

def commit(k: str, readback_sha: str) -> dict:
    r = _load().get(k)
    if not r: raise Hold("EFFECT_UNKNOWN_KEY")
    if r.get("expect_sha") and r["expect_sha"] != readback_sha:
        raise Hold("EFFECT_READBACK_MISMATCH")                   # эффект не совпал с заявленным: не фиксируем как COMMITTED
    rec = {**r, "status": "COMMITTED", "readback_sha": readback_sha, "ts": now()}
    _put(rec); journal.append("EFFECT_COMMIT", "effects", r["kind"], key=k, sha=readback_sha)
    return rec

def reconcile(k: str, read_external: Callable[[str], Optional[str]]) -> str:
    """read_external(target) -> sha текущего внешнего состояния | None (нет эффекта) ; исключение = не удалось прочитать.
    -> COMMITTED | REPEAT_SAFE (эффекта нет, повторять можно) | UNKNOWN (нельзя повторять; HoldUnknown)."""
    r = _load().get(k)
    if not r: raise Hold("EFFECT_UNKNOWN_KEY")
    if r["status"] == "COMMITTED": return "COMMITTED"
    try:
        sha = read_external(r["target"])
    except Exception:
        _put({**r, "status": "UNKNOWN", "ts": now()}); journal.append("EFFECT_UNKNOWN", "effects", r["kind"], key=k)
        raise HoldUnknown("EFFECT_UNKNOWN:" + k[:12])
    if sha is None:
        return "REPEAT_SAFE"
    if r.get("expect_sha") and sha != r["expect_sha"]:
        _put({**r, "status": "UNKNOWN", "ts": now()}); raise HoldUnknown("EFFECT_DIVERGED:" + k[:12])
    commit(k, sha); return "COMMITTED"
