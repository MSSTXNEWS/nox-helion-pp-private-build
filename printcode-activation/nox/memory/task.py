"""TASK — представление памяти одной задачи единой S03 (nox.memory.s03.TaskView)."""
from __future__ import annotations
from .s03 import TaskView, S03


class TaskMemory(TaskView):
    def __init__(self, task_id: str, s03: S03 = None): super().__init__(task_id, s03)
