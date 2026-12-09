"""ACT-RUN-01 Оркестратор (TaskAdmin): владелец очереди, атомарная выдача ID, позиция чтения. Связь: CAN-LOOP-002.

Готовность: TL2 (K1: один проход очереди без дублей, подтверждён на K1). TODO(K1-native): сверить схему SQLite
с живым TaskAdmin (CAN-BLK-008); негативные тесты STOP-epoch/fence — на K1.

Из архива: паттерн claim/fence/epoch/STOP из nox3_gate (CAN-CODE-003), приём карточки — nox3_card.validate_card,
ранжирование — vendor 06_next_task.suggest (адаптер suggest_from_catalog). Сам nox3_store отсутствует в выборке ->
здесь собственная атомарная реализация (BEGIN IMMEDIATE) с теми же гарантиями.
Сам TaskAdmin ничего не исполняет: только выдаёт назначения.
"""
from __future__ import annotations
import re, sqlite3, secrets, hashlib, time
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Optional
from ..common import Hold, state_dir
from ..safety import stop

_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,255}\Z")
LOCK_TTL = 1800     # протухший lock снимается по TTL (ACT-BLK-AUTO)
MAX_ATTEMPTS = 3    # после 3 неудачных оборотов ID уходит в отчёт владельцу (не крутимся вечно)
FINAL_STATUSES = ("PROPOSED", "PARKED")   # PROPOSED: предложение в sandbox (TL<=3), ждёт нативного принятия владельцем

SCHEMA = """
CREATE TABLE IF NOT EXISTS state(id INTEGER PRIMARY KEY CHECK(id=1), epoch INTEGER NOT NULL, stopped INTEGER NOT NULL, read_pos INTEGER NOT NULL);
INSERT OR IGNORE INTO state VALUES(1,0,0,0);
CREATE TABLE IF NOT EXISTS tasks(
 task_id TEXT NOT NULL, revision TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'OPEN',
 value REAL NOT NULL DEFAULT 1, effort REAL NOT NULL DEFAULT 1, deps TEXT NOT NULL DEFAULT '',
 attempt INTEGER NOT NULL DEFAULT 0, fence TEXT, epoch INTEGER, worker TEXT, claimed_at REAL, receipt_sha TEXT,
 PRIMARY KEY(task_id,revision));
"""

@dataclass(frozen=True)
class Assignment:
    task_id: str; revision: str; attempt: int; fence: str; epoch: int; worker: str


class TaskAdmin:
    def __init__(self, db_path: Optional[str] = None):
        self.path = Path(db_path) if db_path else state_dir() / "taskadmin.sqlite"
        self.db = sqlite3.connect(self.path, timeout=20, isolation_level=None)
        self.db.execute("PRAGMA journal_mode=WAL"); self.db.execute("PRAGMA busy_timeout=20000")
        self.db.executescript(SCHEMA)

    @contextmanager
    def _atomic(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield self.db; self.db.execute("COMMIT")
        except BaseException:
            self.db.execute("ROLLBACK"); raise

    # --- приём реестра ---
    def admit_card(self, card: dict, value: float = 1.0, effort: float = 1.0, deps: str = "") -> None:
        """Приём карточки через архивный строгий валидатор (CAN-CODE-003 nox3_card)."""
        from ..vendor_archive import load
        c = load("nox3_card").validate_card(card)
        self.add(c["task_id"], c["revision"], value, effort, deps)

    def add(self, task_id: str, revision: str, value: float = 1.0, effort: float = 1.0, deps: str = "") -> None:
        if not (_NAME.fullmatch(task_id) and _NAME.fullmatch(revision)) or effort <= 0:
            raise Hold("INVALID_TASK_IDENTITY")
        with self._atomic() as c:
            c.execute("INSERT OR IGNORE INTO tasks(task_id,revision,value,effort,deps) VALUES(?,?,?,?,?)",
                      (task_id, revision, value, effort, deps))

    def suggest_from_catalog(self, catalog: dict, accepted=(), blocked=()) -> dict:
        """Адаптер к архивному 06_next_task.suggest (каталог ORIGINAL_295)."""
        from ..vendor_archive import load
        return load("06_next_task").suggest(catalog, set(accepted), set(blocked))

    # --- выбор по value/effort + DAG ---
    def _done_ids(self, c) -> set:
        return {r[0] for r in c.execute("SELECT task_id FROM tasks WHERE status='DONE'")}

    def candidates(self, limit: int = 20, blocked=()) -> list:
        with self._atomic() as c:
            done = self._done_ids(c)
            rows = c.execute("SELECT task_id,revision,value,effort,deps FROM tasks WHERE status='OPEN' AND attempt<?", (MAX_ATTEMPTS,)).fetchall()
        out = []
        for tid, rev, v, e, deps in rows:
            if tid in blocked: continue
            dl = [d for d in re.split(r"[,\s;]+", deps) if d]
            if any(d not in done for d in dl): continue          # DAG: зависимости выполнены
            out.append((v / e, tid, rev))
        out.sort(key=lambda x: (-x[0], x[1]))
        return [{"task_id": t, "revision": r, "score": s} for s, t, r in out[:limit]]

    # --- атомарная выдача ---
    def claim(self, task_id: str, revision: str, worker: str) -> Assignment:
        if not all(_NAME.fullmatch(x) for x in (task_id, revision, worker)):
            raise Hold("INVALID_CLAIM_IDENTITY")
        if stop.is_stopped():
            raise Hold("QUEUE_STOPPED")
        fence = hashlib.sha256(secrets.token_bytes(32)).hexdigest()
        with self._atomic() as c:
            epoch, stopped = c.execute("SELECT epoch,stopped FROM state WHERE id=1").fetchone()
            if stopped: raise Hold("QUEUE_STOPPED")
            row = c.execute("SELECT status,attempt FROM tasks WHERE task_id=? AND revision=?", (task_id, revision)).fetchone()
            if row is None: raise Hold("TASK_REVISION_NOT_FOUND")
            if row[0] != "OPEN": raise Hold("TASK_NOT_OPEN")
            n = c.execute("UPDATE tasks SET status='CLAIMED',attempt=attempt+1,fence=?,epoch=?,worker=?,claimed_at=? "
                          "WHERE task_id=? AND revision=? AND status='OPEN'", (fence, epoch, worker, time.time(), task_id, revision)).rowcount
            if n != 1: raise Hold("CLAIM_FENCE_REFUSED")
        return Assignment(task_id, revision, row[1] + 1, fence, epoch, worker)

    def complete(self, a: Assignment, receipt_sha: str, ok: bool = True) -> None:
        """Закрыть по fence (чужой/старый fence и смена epoch отвергаются)."""
        with self._atomic() as c:
            epoch, stopped = c.execute("SELECT epoch,stopped FROM state WHERE id=1").fetchone()
            if stopped or epoch != a.epoch: raise Hold("EPOCH_CHANGED_OR_STOPPED")
            n = c.execute("UPDATE tasks SET status=?,receipt_sha=? WHERE task_id=? AND revision=? AND fence=? AND status='CLAIMED'",
                          ("DONE" if ok else "OPEN", receipt_sha if ok else None, a.task_id, a.revision, a.fence)).rowcount
            if n != 1: raise Hold("COMPLETE_FENCE_REFUSED")
            if not ok:
                c.execute("UPDATE tasks SET fence=NULL,worker=NULL,claimed_at=NULL,epoch=NULL WHERE task_id=? AND revision=?", (a.task_id, a.revision))

    def finish(self, a: Assignment, status: str, receipt_sha: str = "") -> None:
        """Закрыть назначение НЕ как DONE: PROPOSED (предложение, ждёт владельца) или PARKED (в отчёт владельцу).
        DONE выставляет только complete(ok=True) при PASS (нужно нативное доказательство)."""
        if status not in FINAL_STATUSES:
            raise Hold("FINISH_STATUS_INVALID")
        with self._atomic() as c:
            epoch, stopped = c.execute("SELECT epoch,stopped FROM state WHERE id=1").fetchone()
            if stopped or epoch != a.epoch: raise Hold("EPOCH_CHANGED_OR_STOPPED")
            n = c.execute("UPDATE tasks SET status=?,receipt_sha=? WHERE task_id=? AND revision=? AND fence=? AND status='CLAIMED'",
                          (status, receipt_sha or None, a.task_id, a.revision, a.fence)).rowcount
            if n != 1: raise Hold("FINISH_FENCE_REFUSED")

    def add_many(self, items) -> int:
        """Пакетный приём (одна транзакция). items: (task_id, revision, value, effort, deps). Дубликаты игнорируются."""
        rows = []
        for tid, rev, v, e, deps in items:
            if not (_NAME.fullmatch(tid) and _NAME.fullmatch(rev)) or e <= 0:
                raise Hold("INVALID_TASK_IDENTITY:" + str(tid))
            rows.append((tid, rev, v, e, deps))
        with self._atomic() as c:
            before = c.execute("SELECT count(*) FROM tasks").fetchone()[0]
            c.executemany("INSERT OR IGNORE INTO tasks(task_id,revision,value,effort,deps) VALUES(?,?,?,?,?)", rows)
            return c.execute("SELECT count(*) FROM tasks").fetchone()[0] - before

    def counts(self) -> dict:
        with self._atomic() as c:
            out = {st: n for st, n in c.execute("SELECT status,count(*) FROM tasks GROUP BY status")}
            out["EXHAUSTED"] = c.execute("SELECT count(*) FROM tasks WHERE status='OPEN' AND attempt>=?", (MAX_ATTEMPTS,)).fetchone()[0]
        return out

    def owner_report(self, limit: int = 200) -> dict:
        """Что ждёт владельца: PROPOSED (принять/отклонить на K1), PARKED и исчерпавшие попытки."""
        with self._atomic() as c:
            q = lambda w: [r[0] for r in c.execute(f"SELECT task_id FROM tasks WHERE {w} ORDER BY task_id LIMIT ?", (limit,))]
            return {"proposed": q("status='PROPOSED'"), "parked": q("status='PARKED'"), "exhausted": q(f"status='OPEN' AND attempt>={MAX_ATTEMPTS}")}

    def release_stale(self, ttl: float = LOCK_TTL) -> int:
        """Снять протухший lock по TTL (ACT-BLK-AUTO). Только CLAIMED старше ttl."""
        with self._atomic() as c:
            return c.execute("UPDATE tasks SET status='OPEN',fence=NULL,worker=NULL,epoch=NULL,claimed_at=NULL "
                             "WHERE status='CLAIMED' AND claimed_at < ?", (time.time() - ttl,)).rowcount

    def stop_queue(self) -> int:
        """Защёлкнуть STOP очереди и поднять epoch; задачи не трогаем (как nox3_gate.stop)."""
        with self._atomic() as c:
            e, = c.execute("SELECT epoch FROM state WHERE id=1").fetchone()
            c.execute("UPDATE state SET epoch=?,stopped=1 WHERE id=1", (e + 1,))
        return e + 1

    def advance_read_pos(self, n: int = 1) -> int:
        with self._atomic() as c:
            c.execute("UPDATE state SET read_pos=read_pos+? WHERE id=1", (n,))
            return c.execute("SELECT read_pos FROM state WHERE id=1").fetchone()[0]
