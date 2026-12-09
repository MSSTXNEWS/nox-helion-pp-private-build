"""ACT-MEM TASK: изолированная память одной задачи (ID) — создаётся на оборот, архивируется при закрытии. Готовность: TL2."""
from __future__ import annotations
import json, time
from ..common import state_dir, atomic_write_json
from ..safety import secrets_guard

class TaskMemory:
    def __init__(self, task_id: str):
        self.task_id = task_id; self.items: list = []; self.opened = time.time()
    def note(self, kind: str, text: str, **meta):
        secrets_guard.assert_clean(text, "memory.task")
        self.items.append({"ts": time.time(), "kind": kind, "text": text[:4000], **meta})
    def close(self, outcome: str) -> str:
        p = state_dir() / "task_memory" / f"{self.task_id}.json"
        atomic_write_json(p, {"task_id": self.task_id, "outcome": outcome, "opened": self.opened, "closed": time.time(), "items": self.items})
        return str(p)
