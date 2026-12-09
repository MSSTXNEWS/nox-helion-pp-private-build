"""Atomic claim and STOP for the isolated NOX3 fixture queue."""
import hashlib
import re
import secrets

from nox3_store import atomic

_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,255}\Z")
_MAX = (1 << 63) - 1


class Hold(RuntimeError):
    """No requested effect was committed."""


def _identifier(v):
    return type(v) is str and _NAME.fullmatch(v) is not None


def _counter(v):
    return type(v) is int and 0 <= v < _MAX


def _state(conn):
    row = conn.execute("SELECT epoch,stopped FROM state WHERE id=1").fetchone()
    if row is None or not _counter(row[0]) or type(row[1]) is not int or row[1] not in (0, 1):
        raise Hold("INVALID_QUEUE_STATE")
    return row[0], row[1]


def claim(db, task_id, revision, worker):
    """Claim exactly one OPEN task revision and return its committed fencing tuple."""
    if not all(_identifier(v) for v in (task_id, revision, worker)):
        raise Hold("INVALID_CLAIM_IDENTITY")
    fence = hashlib.sha256(secrets.token_bytes(32)).hexdigest()
    with atomic(db) as conn:
        epoch, stopped = _state(conn)
        if stopped:
            raise Hold("QUEUE_STOPPED")
        row = conn.execute("SELECT status,attempt,fence,worker,receipt_sha FROM tasks "
                           "WHERE task_id=? AND revision=?", (task_id, revision)).fetchone()
        if row is None:
            raise Hold("TASK_REVISION_NOT_FOUND")
        status, previous, prior_fence, prior_worker, receipt = row
        if status != "OPEN":
            raise Hold("TASK_NOT_OPEN")
        if not _counter(previous) or prior_fence is not None or prior_worker is not None or receipt is not None:
            raise Hold("OPEN_TASK_STATE_INCONSISTENT")
        attempt = previous + 1
        updated = conn.execute(
            "UPDATE tasks SET status='CLAIMED',attempt=?,fence=?,epoch=?,worker=? "
            "WHERE task_id=? AND revision=? AND status='OPEN' AND attempt=? "
            "AND fence IS NULL AND worker IS NULL AND receipt_sha IS NULL "
            "AND EXISTS (SELECT 1 FROM state WHERE id=1 AND epoch=? AND stopped=0)",
            (attempt, fence, epoch, worker, task_id, revision, previous, epoch),
        )
        if updated.rowcount != 1:
            raise Hold("CLAIM_FENCE_REFUSED")
        result = {
            "task_id": task_id, "revision": revision, "attempt": attempt,
            "fence": fence, "epoch": epoch, "worker": worker,
        }
    return result


def stop(db):
    """Latch STOP and increase the epoch, without releasing or mutating any task."""
    with atomic(db) as conn:
        epoch, _ = _state(conn)
        if epoch + 1 >= _MAX:
            raise Hold("EPOCH_LIMIT")
        new_epoch = epoch + 1
        changed = conn.execute("UPDATE state SET epoch=?,stopped=1 WHERE id=1 AND epoch=?", (new_epoch, epoch))
        if changed.rowcount != 1:
            raise Hold("STOP_FENCE_REFUSED")
    return new_epoch
