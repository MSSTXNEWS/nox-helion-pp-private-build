"""IMP-ORCH-001/004/015 + CAN-RULE-026: durable-чекпоинт шага цикла, graceful drain по STOP, идемпотентный ключ шага.

Готовность: TL1 (клон). TODO(K1-native): сверить схему с живым TaskAdmin, kill -9 посреди шага (CAN-BLK-009 нативно).
Чекпоинт хранит ТОЛЬКО результат завершённого шага (JSON, без секретов); возобновление пропускает завершённые шаги
(идемпотентный ключ = sha256(task|run|step|input_sha)), побочные эффекты шага повторно не исполняются.
Drain: по STOP шаг не обрывается посреди — цикл останавливается ПОСЛЕ текущего шага с сохранением; снять STOP код не может.
"""
from __future__ import annotations
import json, sqlite3, threading
from pathlib import Path
from typing import Callable, Optional, Sequence
from ..common import Hold, state_dir, sha256_text, now
from ..safety import secrets_guard, stop

SCHEMA = """CREATE TABLE IF NOT EXISTS ckpt(
 task_id TEXT NOT NULL, run_id TEXT NOT NULL, step_no INTEGER NOT NULL, step TEXT NOT NULL, idem_key TEXT NOT NULL,
 state_json TEXT NOT NULL, ts REAL NOT NULL, PRIMARY KEY(task_id,run_id,step_no));
CREATE UNIQUE INDEX IF NOT EXISTS ux_idem ON ckpt(idem_key);"""


class Drained(Hold):
    """Цикл остановлен по drain (STOP/запрос) после сохранения чекпоинта; не ошибка шага."""


def idem_key(task_id: str, run_id: str, step: str, input_obj=None) -> str:
    return sha256_text(json.dumps([task_id, run_id, step, input_obj], sort_keys=True, ensure_ascii=False, default=str))


class DrainControl:
    """IMP-ORCH-004. drain = локальный запрос ИЛИ STOP владельца (fail-closed). Сброса нет: новый экземпляр = новый цикл после снятия STOP владельцем."""
    def __init__(self):
        self._ev = threading.Event(); self.reason = ""
    def request_drain(self, reason: str = "requested") -> None:
        self.reason = self.reason or reason[:200]; self._ev.set()
    def should_drain(self) -> bool:
        if self._ev.is_set():
            return True
        if stop.is_stopped():
            self.request_drain("STOP"); return True
        return False


class Checkpointer:
    def __init__(self, path=None):
        self.path = Path(path) if path else state_dir() / "checkpoints.sqlite"
        self.db = sqlite3.connect(self.path, timeout=20, isolation_level=None, check_same_thread=False)
        self.db.execute("PRAGMA journal_mode=WAL"); self.db.executescript(SCHEMA)
        self._lk = threading.Lock()

    def save(self, task_id: str, run_id: str, step_no: int, step: str, state, key: str = "") -> bool:
        """True = записан впервые; False = такой идемпотентный ключ уже есть (повтор не дублирует)."""
        blob = json.dumps(state, ensure_ascii=False, sort_keys=True, default=str)
        secrets_guard.assert_clean(blob, "checkpoint")
        key = key or idem_key(task_id, run_id, step)
        with self._lk:
            try:
                self.db.execute("INSERT INTO ckpt VALUES(?,?,?,?,?,?,?)", (task_id, run_id, step_no, step, key, blob, now()))
                return True
            except sqlite3.IntegrityError:
                return False

    def load(self, task_id: str, run_id: str) -> list:
        return [(n, s, json.loads(b)) for n, s, b in self.db.execute(
            "SELECT step_no,step,state_json FROM ckpt WHERE task_id=? AND run_id=? ORDER BY step_no", (task_id, run_id))]

    def resume_point(self, task_id: str, run_id: str) -> int:
        """Номер следующего шага (0 = с начала)."""
        r = self.db.execute("SELECT max(step_no) FROM ckpt WHERE task_id=? AND run_id=?", (task_id, run_id)).fetchone()[0]
        return 0 if r is None else r + 1

    def run_steps(self, task_id: str, run_id: str, steps: Sequence, drain: Optional[DrainControl] = None,
                  on_step: Optional[Callable] = None) -> dict:
        """steps: [(name, fn(ctx)->json-serializable)], ctx = результаты предыдущих шагов {name: result}.
        Завершённые шаги не исполняются повторно. Между шагами проверяется drain: сохранили -> Drained."""
        drain = drain or DrainControl()
        ctx = {s: st for _, s, st in self.load(task_id, run_id)}
        start = self.resume_point(task_id, run_id)
        for i, (name, fn) in enumerate(steps):
            if i < start:
                continue
            if drain.should_drain():
                raise Drained(f"DRAINED_BEFORE:{name}:{drain.reason}")
            out = fn(dict(ctx))
            self.save(task_id, run_id, i, name, out, idem_key(task_id, run_id, name, i))
            ctx[name] = out
            if on_step: on_step(i, name)
        return ctx
