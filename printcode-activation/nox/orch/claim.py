"""IMP-ORCH-013/014: атомарный захват СЛЕДУЮЩЕЙ задачи одним шагом (аналог SELECT ... FOR UPDATE SKIP LOCKED). Готовность: TL1.

SQLite: BEGIN IMMEDIATE (один писатель) -> выбрать лучший OPEN по value/effort с учётом DAG -> UPDATE ... AND status='OPEN' -> COMMIT.
Конкурент не блокируется на чужой строке и не получает её (rowcount!=1 -> следующий кандидат). fence-токен выдаётся на каждый захват.
STOP/epoch как в TaskAdmin.claim. Для Postgres (если когда-либо) — готовый SQL: PG_SKIP_LOCKED_SQL (не выполняется кодом пакета).
"""
from __future__ import annotations
import hashlib, re, secrets, time
from typing import Optional
from ..common import Hold
from ..safety import stop
from .taskadmin import TaskAdmin, Assignment, MAX_ATTEMPTS, _NAME

PG_SKIP_LOCKED_SQL = ("UPDATE tasks SET status='CLAIMED', attempt=attempt+1, fence=%(fence)s, worker=%(worker)s, claimed_at=now() "
                      "WHERE (task_id,revision) = (SELECT task_id,revision FROM tasks WHERE status='OPEN' AND attempt<%(max)s "
                      "ORDER BY value/effort DESC, task_id FOR UPDATE SKIP LOCKED LIMIT 1) RETURNING task_id,revision,attempt;")


def claim_next(admin: TaskAdmin, worker: str, blocked=()) -> Optional[Assignment]:
    """None = нет доступных задач. Hold при STOP."""
    if not _NAME.fullmatch(worker): raise Hold("INVALID_CLAIM_IDENTITY")
    if stop.is_stopped(): raise Hold("QUEUE_STOPPED")
    fence = hashlib.sha256(secrets.token_bytes(32)).hexdigest()
    with admin._atomic() as c:
        epoch, stopped = c.execute("SELECT epoch,stopped FROM state WHERE id=1").fetchone()
        if stopped: raise Hold("QUEUE_STOPPED")
        done = admin._done_ids(c)
        rows = c.execute("SELECT task_id,revision,value,effort,deps,attempt FROM tasks WHERE status='OPEN' AND attempt<?", (MAX_ATTEMPTS,)).fetchall()
        cands = []
        for tid, rev, v, e, deps, att in rows:
            if tid in blocked: continue
            if any(d not in done for d in re.split(r"[,\s;]+", deps) if d): continue
            cands.append((-(v / e), tid, rev, att))
        for _, tid, rev, att in sorted(cands):
            n = c.execute("UPDATE tasks SET status='CLAIMED',attempt=attempt+1,fence=?,epoch=?,worker=?,claimed_at=? "
                          "WHERE task_id=? AND revision=? AND status='OPEN'", (fence, epoch, worker, time.time(), tid, rev)).rowcount
            if n == 1:
                return Assignment(tid, rev, att + 1, fence, epoch, worker)
    return None
